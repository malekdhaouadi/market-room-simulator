"""Tests de la correction 4B (IA) : cible du dernier jour et validation glissante."""
from datetime import datetime, timedelta
import random


def _seed(db, symbole="BNP.PA", n=200):
    from app.models import Actif, DonneeMarche
    actif = db.query(Actif).filter(Actif.symbole == symbole).first()
    random.seed(1)
    price = 50.0
    for i in range(n):
        price *= 1 + random.gauss(0, 0.015)
        db.add(DonneeMarche(actif_id=actif.id, date=datetime.utcnow() - timedelta(days=n - i),
                            cloture=price, volume=1_000_000))
    db.commit()
    return actif


def test_dernier_jour_sans_cible(db):
    from app.services import ai
    actif = _seed(db)
    df = ai._load_dataframe(db, actif)
    assert df["target"].isna().iloc[-1]           # lendemain inconnu : pas d'étiquette
    assert df["target"].iloc[:-1].notna().all()


def test_metriques_de_validation(db):
    from app.services import ai
    actif = _seed(db)
    ai.invalidate_cache()
    model, metrics = ai._get_or_train_model(db, actif, force_retrain=True)
    assert 0 <= metrics["accuracy_validation"] <= 1
    assert 0 <= metrics["accuracy_naif"] <= 1
    # sur une marche aléatoire, l'exactitude de validation reste loin de celle d'entraînement
    assert metrics["accuracy_validation"] < metrics["accuracy_train"]
