import pytest
from app.services.quiz_data import QUIZ_QUESTIONS


# ---------- Quiz ----------

def test_quiz_init_returns_10_questions(client, auth_headers):
    r = client.post("/gamification/quiz/init", headers=auth_headers)
    assert r.status_code == 200
    body = r.json()
    assert body["deja_fait"] is False
    assert len(body["questions"]) == 10
    # pas de bonne_reponse exposée
    assert "bonne_reponse" not in body["questions"][0]


def test_quiz_submit_all_correct_assigns_expert(client, auth_headers):
    r = client.post("/gamification/quiz/init", headers=auth_headers)
    questions = r.json()["questions"]
    answers = {
        q["id"]: next(qq["bonne_reponse"] for qq in QUIZ_QUESTIONS if qq["id"] == q["id"])
        for q in questions
    }
    r = client.post(
        "/gamification/quiz/submit",
        headers=auth_headers,
        json={"reponses": answers},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["score"] == 10
    assert body["niveau_attribue"] == "EXPERT"
    assert body["xp_gagne"] == 20


def test_quiz_submit_zero_assigns_debutant(client, auth_headers):
    r = client.post("/gamification/quiz/init", headers=auth_headers)
    questions = r.json()["questions"]
    answers = {q["id"]: 99 for q in questions}  # toutes fausses
    r = client.post(
        "/gamification/quiz/submit",
        headers=auth_headers,
        json={"reponses": answers},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["score"] == 0
    assert body["niveau_attribue"] == "DEBUTANT"


def test_quiz_submit_twice_fails(client, auth_headers):
    client.post(
        "/gamification/quiz/submit",
        headers=auth_headers,
        json={"reponses": {1: 0, 2: 0, 3: 0}},
    )
    r = client.post(
        "/gamification/quiz/submit",
        headers=auth_headers,
        json={"reponses": {1: 0}},
    )
    assert r.status_code == 400


# ---------- Leçons ----------

def test_list_lecons_debutant_accessible(client, auth_headers):
    r = client.get("/gamification/lecons/DEBUTANT", headers=auth_headers)
    assert r.status_code == 200
    body = r.json()
    assert body["parcours"] == "DEBUTANT"
    assert len(body["lecons"]) == 4
    assert body["lecons"][0]["statut"] == "DEBLOQUE"
    assert body["lecons"][1]["statut"] == "VERROUILLE"


def test_list_lecons_expert_locked_for_debutant(client, auth_headers):
    r = client.get("/gamification/lecons/EXPERT", headers=auth_headers)
    assert r.status_code == 403


def test_complete_first_lecon_adds_xp(client, auth_headers):
    r = client.post("/gamification/lecons/1/complete", headers=auth_headers)
    assert r.status_code == 200
    body = r.json()
    assert body["lecon_id"] == 1
    assert body["xp_gagne"] == 10

    # progression
    r = client.get("/gamification/lecons/DEBUTANT", headers=auth_headers)
    body = r.json()
    assert body["lecons"][0]["statut"] == "TERMINE"
    assert body["lecons"][1]["statut"] == "DEBLOQUE"
    assert body["progression_pct"] == 25.0


def test_complete_second_lecon_without_first_fails(client, auth_headers):
    r = client.post("/gamification/lecons/2/complete", headers=auth_headers)
    assert r.status_code == 400


def test_complete_all_debutant_awards_badge(client, auth_headers):
    for lid in (1, 2, 3, 4):
        r = client.post(f"/gamification/lecons/{lid}/complete", headers=auth_headers)
        assert r.status_code == 200, r.text

    # dernier complete doit avoir awarded le badge
    assert r.json()["nouveaux_badges"][0]["code"] == "badge_debutant"

    # vérifier via /badges
    r = client.get("/gamification/badges", headers=auth_headers)
    badges = {b["code"]: b for b in r.json()}
    assert badges["badge_debutant"]["obtenu"] is True
    assert badges["badge_intermediaire"]["obtenu"] is False


# ---------- Progress ----------

def test_progress_reflects_xp_and_capital(client, auth_headers):
    client.post(
        "/gamification/quiz/submit",
        headers=auth_headers,
        json={"reponses": {1: 1, 2: 0, 3: 1}},  # 3 bonnes → DEBUTANT
    )
    client.post("/gamification/lecons/1/complete", headers=auth_headers)
    r = client.get("/gamification/progress", headers=auth_headers)
    assert r.status_code == 200
    body = r.json()
    assert body["quiz_fait"] is True
    assert body["xp_total"] >= 20 + 10
    assert body["xp_rang"] in ("Novice", "Analyste")
    assert body["capital_total_possible"] > 0


# ---------- Leaderboard ----------

def test_leaderboard_returns_entries(client, auth_headers):
    client.post(
        "/gamification/quiz/submit",
        headers=auth_headers,
        json={"reponses": {1: 1}},
    )
    r = client.get("/gamification/leaderboard", headers=auth_headers)
    assert r.status_code == 200
    body = r.json()
    assert isinstance(body, list)
    if body:
        assert body[0]["rang"] == 1
        assert "xp_total" in body[0]


# ---------- Apports ----------

def test_redeem_parcours_debutant_before_completion_fails(client, auth_headers):
    r = client.post(
        "/gamification/apports/redeem?code=PARCOURS_DEBUTANT",
        headers=auth_headers,
    )
    assert r.status_code == 400


def test_redeem_parcours_debutant_after_completion(client, auth_headers):
    for lid in (1, 2, 3, 4):
        client.post(f"/gamification/lecons/{lid}/complete", headers=auth_headers)

    r = client.post(
        "/gamification/apports/redeem?code=PARCOURS_DEBUTANT",
        headers=auth_headers,
    )
    assert r.status_code == 200
    body = r.json()
    assert body["code"] == "PARCOURS_DEBUTANT"
    assert body["montant"] == 2000.0
    assert body["nouveau_solde"] == pytest.approx(7000.0, abs=0.01)

    # deuxième tentative → 400
    r = client.post(
        "/gamification/apports/redeem?code=PARCOURS_DEBUTANT",
        headers=auth_headers,
    )
    assert r.status_code == 400