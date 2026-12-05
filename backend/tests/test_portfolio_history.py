from datetime import datetime
from types import SimpleNamespace

import pytest
from fastapi import HTTPException


def _place_order(client, headers, monkeypatch, sens, quantity, price=100.0):
    monkeypatch.setattr("app.services.orders.get_quote", lambda _: (price, "test"))
    return client.post(
        "/orders",
        headers=headers,
        json={
            "symbole": "AAPL",
            "sens": sens,
            "quantite": quantity,
            "type": "MARCHE",
            "confirm_risky": True,
        },
    )


def test_history_reconstructs_cash_and_positions_from_executed_transactions(
    client, auth_headers, db, monkeypatch
):
    from app.models import TransactionOrdre

    assert _place_order(client, auth_headers, monkeypatch, "ACHAT", 10).status_code == 201
    assert _place_order(
        client, auth_headers, monkeypatch, "VENTE", 2, price=110.0
    ).status_code == 201

    transactions = db.query(TransactionOrdre).order_by(TransactionOrdre.id).all()
    transactions[0].date = datetime(2024, 1, 8, 12)
    transactions[1].date = datetime(2024, 1, 9, 12)
    db.commit()

    candles = [
        SimpleNamespace(date=datetime(2024, 1, 6), cloture=99),
        SimpleNamespace(date=datetime(2024, 1, 8), cloture=105),
        SimpleNamespace(date=datetime(2024, 1, 9), cloture=108),
    ]
    monkeypatch.setattr(
        "app.services.market.get_history", lambda _db, _symbol, _period: candles
    )

    response = client.get(
        "/portfolio/history?start_date=2024-01-08&end_date=2024-01-09",
        headers=auth_headers,
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["count"] == 2
    monday, tuesday = body["points"]
    assert [p["date"] for p in body["points"]] == ["2024-01-08", "2024-01-09"]

    # Capital 5000 au lieu de 100000 → recalculs
    assert monday["solde"] == pytest.approx(3_999.0)        # 5000 - 1000 - 1
    assert monday["valeur_positions"] == pytest.approx(1_050.0)   # 10 × 105
    assert monday["valeur_totale"] == pytest.approx(5_049.0)      # 3999 + 1050

    assert tuesday["solde"] == pytest.approx(4_218.78)      # 3999 + 220 - 0.22
    assert tuesday["valeur_positions"] == pytest.approx(864.0)    # 8 × 108
    assert tuesday["valeur_totale"] == pytest.approx(5_082.78)    # 4218.78 + 864
    assert tuesday["nombre_positions_ouvertes"] == 1


def test_current_history_point_matches_portfolio_get(client, auth_headers, monkeypatch):
    from datetime import datetime, timezone



    assert _place_order(client, auth_headers, monkeypatch, "ACHAT", 2).status_code == 201
    today = datetime.now(timezone.utc).date()
    monkeypatch.setattr("app.services.market.get_history", lambda *_args: [])
    monkeypatch.setattr(
        "app.services.portfolio.get_quote", lambda _symbol: (120.0, "test")
    )

    portfolio = client.get("/portfolio", headers=auth_headers)
    history = client.get("/portfolio/history", headers=auth_headers)
    assert portfolio.status_code == history.status_code == 200

    if today.weekday() < 5:
        point = history.json()["points"][-1]
        for field in (
            "solde",
            "valeur_positions",
            "valeur_totale",
            "plus_value_totale",
            "performance_pct",
            "nombre_positions_ouvertes",
        ):
            assert point[field] == portfolio.json()[field]
        assert point["date"] == today.isoformat()


@pytest.mark.parametrize(
    ("query", "detail"),
    [
        ("start_date=2024-02-02&end_date=2024-02-01", "start_date"),
        ("end_date=2999-01-01", "end_date"),
        ("period=invalid", "Période invalide"),
    ],
)
def test_history_rejects_invalid_date_ranges(client, auth_headers, query, detail):
    response = client.get(f"/portfolio/history?{query}", headers=auth_headers)
    assert response.status_code == 400
    assert detail in response.json()["detail"]


def test_history_does_not_fallback_to_average_price_when_market_history_fails(
    client, auth_headers, monkeypatch
):
    assert _place_order(client, auth_headers, monkeypatch, "ACHAT", 2).status_code == 201

    def unavailable(*_args):
        raise HTTPException(status_code=503, detail="Aucune donnée de marché")

    monkeypatch.setattr("app.services.market.get_history", unavailable)
    response = client.get("/portfolio/history?period=1mo", headers=auth_headers)
    assert response.status_code == 503
    assert response.json()["detail"] == "Aucune donnée de marché"


def test_history_requires_authentication(client):
    response = client.get("/portfolio/history")
    assert response.status_code == 401
