"""
Tests for new gamification endpoints and rules.
All existing tests in test_gamification.py remain untouched.
"""

import pytest
from app.services.quiz_data import QUIZ_QUESTIONS
from app.services.lecons_data import LECONS, get_lecon_by_id


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

QUESTION_TYPES_SET = {"qcm", "vrai_faux", "calcul", "ordonner", "associer", "scenario"}


def _question_steps(lecon):
    return [(i, s) for i, s in enumerate(lecon["etapes"]) if s["type"] in QUESTION_TYPES_SET]


def _correct_answer(step):
    t = step["type"]
    if t in ("qcm", "scenario"):
        return step["bonne_reponse"]
    if t == "vrai_faux":
        return step["bonne_reponse"]
    if t == "calcul":
        return step["bonne_reponse"]
    if t == "ordonner":
        return step["ordre_correct"]
    if t == "associer":
        return step["paires"]
    return None


def _wrong_answer(step):
    t = step["type"]
    if t in ("qcm", "scenario"):
        return (step["bonne_reponse"] + 1) % 4
    if t == "vrai_faux":
        return not step["bonne_reponse"]
    if t == "calcul":
        return step["bonne_reponse"] + step["tolerance"] * 10
    if t == "ordonner":
        lst = list(step["ordre_correct"])
        if len(lst) >= 2:
            lst[0], lst[1] = lst[1], lst[0]
        return lst
    if t == "associer":
        paires = step["paires"]
        if len(paires) >= 2:
            return [{"gauche": paires[0]["gauche"], "droite": paires[1]["droite"]},
                    {"gauche": paires[1]["gauche"], "droite": paires[0]["droite"]}] + paires[2:]
        return paires
    return None


def _build_all_correct_new(lecon_id):
    lecon = get_lecon_by_id(lecon_id)
    reponses = {}
    for i, step in enumerate(lecon["etapes"]):
        if step["type"] in QUESTION_TYPES_SET:
            reponses[str(i)] = _correct_answer(step)
    return reponses


# =====================================================================
# Content tests â€” lesson structure
# =====================================================================

class TestLeconContent:
    def test_all_12_lecons_have_8_to_10_steps(self):
        for l in LECONS:
            count = len(l["etapes"])
            assert 8 <= count <= 10, (
                f"leçon {l['id']} ({l['titre']}) a {count} Ã©tapes, attendu 8-10."
            )

    def test_no_card_exceeds_60_words(self):
        for l in LECONS:
            for step in l["etapes"]:
                if step["type"] == "carte":
                    words = len(step["texte"].split())
                    assert words <= 60, (
                        f"leçon {l['id']} carte '{step['titre']}': {words} mots > 60."
                    )

    def test_each_concept_card_is_followed_by_a_question(self):
        question_types = QUESTION_TYPES_SET
        for lesson in LECONS:
            if lesson.get("boss"):
                assert sum(step["type"] == "carte" for step in lesson["etapes"]) == 1
                intro = lesson["etapes"][0]
                assert len(intro["texte"].splitlines()) == 2
                continue
            for index, step in enumerate(lesson["etapes"]):
                if step["type"] != "carte" or step["titre"] in ("Accroche", "À retenir"):
                    continue
                assert "Dans Kairo :" in step.get("kai", "")
                assert index + 1 < len(lesson["etapes"])
                assert lesson["etapes"][index + 1]["type"] in question_types

    def test_answer_indices_and_visual_payloads_are_valid(self):
        for lesson in LECONS:
            for step in lesson["etapes"]:
                if step["type"] in ("qcm", "scenario"):
                    assert 0 <= step["bonne_reponse"] < len(step["options"])
                if step["type"] == "ordonner":
                    assert sorted(step["ordre_correct"]) == list(range(len(step["elements"])))
                if step["type"] == "associer":
                    assert len({pair["gauche"] for pair in step["paires"]}) == len(step["paires"])
                    assert len({pair["droite"] for pair in step["paires"]}) == len(step["paires"])
                visual = step.get("visuel")
                if visual:
                    assert visual["kind"] in {"chandeliers", "courbe", "barres"}
                    assert "data" in visual

    def test_every_lesson_has_at_least_3_question_steps(self):
        for l in LECONS:
            q_count = sum(1 for s in l["etapes"] if s["type"] in QUESTION_TYPES_SET)
            assert q_count >= 3, (
                f"leçon {l['id']} n'a que {q_count} question(s), attendu â‰¥ 3."
            )

    def test_boss_lessons_have_8_question_steps(self):
        for l in LECONS:
            if l.get("boss"):
                q_count = sum(1 for s in l["etapes"] if s["type"] in QUESTION_TYPES_SET)
                assert q_count == 8, (
                    f"Boss leçon {l['id']} a {q_count} questions, attendu 8."
                )

    def test_boss_seuil_is_75(self):
        for l in LECONS:
            if l.get("boss"):
                assert l["seuil"] == 75, f"leçon {l['id']} boss: seuil={l['seuil']}, attendu 75."

    def test_non_boss_seuil_is_66(self):
        for l in LECONS:
            if not l.get("boss"):
                assert l["seuil"] == 66, f"leçon {l['id']}: seuil={l['seuil']}, attendu 66."

    def test_at_least_4_step_types_per_parcours(self):
        for parcours in ("DEBUTANT", "INTERMEDIAIRE", "EXPERT"):
            types_seen = set()
            for l in LECONS:
                if l["parcours"] == parcours:
                    for s in l["etapes"]:
                        types_seen.add(s["type"])
            assert len(types_seen) >= 4, (
                f"Parcours {parcours} n'utilise que {len(types_seen)} types d'Ã©tape."
            )

    def test_qcm_has_exactly_4_options(self):
        for l in LECONS:
            for step in l["etapes"]:
                if step["type"] in ("qcm", "scenario"):
                    assert len(step["options"]) == 4, (
                        f"leçon {l['id']}: qcm/scenario a {len(step['options'])} options."
                    )

    def test_all_steps_have_valid_types(self):
        valid = {"carte", "qcm", "vrai_faux", "calcul", "ordonner", "associer", "scenario"}
        for l in LECONS:
            for s in l["etapes"]:
                assert s["type"] in valid, (
                    f"leçon {l['id']} type inconnu: '{s['type']}'."
                )


# =====================================================================
# GET /gamification/lecon/{id}
# =====================================================================

class TestGetLecon:
    def test_returns_etapes(self, client, auth_headers):
        r = client.get("/gamification/lecon/1", headers=auth_headers)
        assert r.status_code == 200
        body = r.json()
        assert body["id"] == 1
        assert 8 <= len(body["etapes"]) <= 10

    def test_exposes_boss_and_seuil(self, client, auth_headers):
        r = client.get("/gamification/lecon/1", headers=auth_headers)
        body = r.json()
        assert "boss" in body
        assert "seuil" in body
        assert body["boss"] is False
        assert body["seuil"] == 66

    def test_boss_lecon_flags(self, client, admin_headers):
        r = client.get("/gamification/lecon/4", headers=admin_headers)
        body = r.json()
        assert body["boss"] is True
        assert body["seuil"] == 75

    def test_no_answer_leakage_for_every_question_type(self, client, admin_headers):
        private_fields = {
            "qcm": {"bonne_reponse", "explication"},
            "vrai_faux": {"bonne_reponse", "explication"},
            "calcul": {"bonne_reponse", "explication"},
            "ordonner": {"ordre_correct", "explication"},
            "associer": {"paires", "bonne_reponse", "explication"},
            "scenario": {"bonne_reponse", "explication"},
        }
        for lesson in LECONS:
            response = client.get(
                f"/gamification/lecon/{lesson['id']}",
                headers=admin_headers,
            )
            assert response.status_code == 200
            for step in response.json()["etapes"]:
                assert private_fields.get(step["type"], set()).isdisjoint(step)
                if step["type"] == "associer":
                    assert set(step) >= {"gauches", "droites"}

    def test_no_answer_leakage_associer(self, client, admin_headers):
        # Find a lesson with associer step
        from app.services.lecons_data import LECONS as ALL_LECONS
        lecon_with_assoc = next(
            (l for l in ALL_LECONS
             if any(s["type"] == "associer" for s in l["etapes"])), None
        )
        if lecon_with_assoc is None:
            pytest.skip("Pas de leçon avec associer dans les donnÃ©es")
        r = client.get(f"/gamification/lecon/{lecon_with_assoc['id']}", headers=admin_headers)
        for step in r.json()["etapes"]:
            if step["type"] == "associer":
                assert "paires" not in step
                assert "bonne_reponse" not in step
                assert "gauches" in step
                assert "droites" in step

    def test_locked_lecon_requires_previous(self, client, auth_headers):
        r = client.get("/gamification/lecon/2", headers=auth_headers)
        assert r.status_code == 400

    def test_locked_lecon_accessible_after_previous(self, client, auth_headers):
        client.post("/gamification/lecons/1/complete", headers=auth_headers)
        r = client.get("/gamification/lecon/2", headers=auth_headers)
        assert r.status_code == 200

    def test_unknown_lecon_returns_404(self, client, auth_headers):
        r = client.get("/gamification/lecon/999", headers=auth_headers)
        assert r.status_code == 404

    def test_locked_parcours_returns_403_for_debutant(self, client, auth_headers):
        """DEBUTANT user cannot access EXPERT lessons."""
        r = client.get("/gamification/lecon/9", headers=auth_headers)
        assert r.status_code == 403

    def test_intermediaire_can_access_lesson_5(self, client, db):
        """INTERMEDIAIRE user can start lesson 5 without completing DEBUTANT."""
        from app.models import Utilisateur
        from app.models.enums import Niveau
        payload = {"nom": "Inter User", "email": "inter@test.com", "mot_de_passe": "password123"}
        client.post("/auth/register", json=payload)
        user = db.query(Utilisateur).filter(Utilisateur.email == "inter@test.com").first()
        user.niveau = Niveau.INTERMEDIAIRE
        db.commit()
        r = client.post("/auth/login",
                        data={"username": "inter@test.com", "password": "password123"})
        token = r.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        r = client.get("/gamification/lecon/5", headers=headers)
        assert r.status_code == 200
        assert r.json()["statut"] == "DEBLOQUE"
        assert client.get("/gamification/lecons/DEBUTANT", headers=headers).status_code == 200
        intermediaire = client.get("/gamification/lecons/INTERMEDIAIRE", headers=headers)
        assert intermediaire.json()["lecons"][0]["statut"] == "DEBLOQUE"

    def test_debutant_gets_403_on_intermediaire_lecon(self, client, auth_headers):
        r = client.get("/gamification/lecon/5", headers=auth_headers)
        assert r.status_code == 403

    def test_admin_bypasses_access_rules(self, client, admin_headers):
        r = client.get("/gamification/lecon/9", headers=admin_headers)
        assert r.status_code == 200
        assert 8 <= len(r.json()["etapes"]) <= 10


# =====================================================================
# POST /gamification/lecon/{id}/verifier
# =====================================================================

class TestVerifierEtape:
    def _get_first_question_index(self, lecon_id):
        lecon = get_lecon_by_id(lecon_id)
        for i, s in enumerate(lecon["etapes"]):
            if s["type"] in QUESTION_TYPES_SET:
                return i, s
        return None, None

    def test_correct_qcm_returns_true(self, client, auth_headers):
        lecon = get_lecon_by_id(1)
        idx, step = next((i, s) for i, s in enumerate(lecon["etapes"])
                         if s["type"] == "qcm")
        r = client.post(
            "/gamification/lecon/1/verifier",
            headers=auth_headers,
            json={"etape": idx, "reponse": step["bonne_reponse"]},
        )
        assert r.status_code == 200
        assert r.json()["correct"] is True
        assert "correction" in r.json()
        assert "explication" in r.json()

    def test_wrong_qcm_returns_false(self, client, auth_headers):
        lecon = get_lecon_by_id(1)
        idx, step = next((i, s) for i, s in enumerate(lecon["etapes"])
                         if s["type"] == "qcm")
        wrong = (step["bonne_reponse"] + 1) % 4
        r = client.post(
            "/gamification/lecon/1/verifier",
            headers=auth_headers,
            json={"etape": idx, "reponse": wrong},
        )
        assert r.status_code == 200
        assert r.json()["correct"] is False

    def test_vrai_faux_correct(self, client, admin_headers):
        lecon = next((l for l in LECONS
                      if any(s["type"] == "vrai_faux" for s in l["etapes"])), None)
        assert lecon, "No vrai_faux step found"
        idx, step = next((i, s) for i, s in enumerate(lecon["etapes"])
                         if s["type"] == "vrai_faux")
        r = client.post(
            f"/gamification/lecon/{lecon['id']}/verifier",
            headers=admin_headers,
            json={"etape": idx, "reponse": step["bonne_reponse"]},
        )
        assert r.status_code == 200
        assert r.json()["correct"] is True

    def test_vrai_faux_string_answer_is_parsed(self, client, admin_headers):
        lecon = next(l for l in LECONS if any(s["type"] == "vrai_faux" for s in l["etapes"]))
        idx, step = next((i, s) for i, s in enumerate(lecon["etapes"]) if s["type"] == "vrai_faux")
        for response, expected in (
            ("vrai" if step["bonne_reponse"] else "faux", True),
            ("faux" if step["bonne_reponse"] else "vrai", False),
        ):
            result = client.post(
                f"/gamification/lecon/{lecon['id']}/verifier",
                headers=admin_headers,
                json={"etape": idx, "reponse": response},
            )
            assert result.status_code == 200
            assert result.json()["correct"] is expected

    def test_calcul_within_tolerance(self, client, admin_headers):
        lecon = next((l for l in LECONS
                      if any(s["type"] == "calcul" for s in l["etapes"])), None)
        assert lecon, "No calcul step found"
        idx, step = next((i, s) for i, s in enumerate(lecon["etapes"])
                         if s["type"] == "calcul")
        # Accept comma decimal
        val_str = str(step["bonne_reponse"]).replace(".", ",")
        r = client.post(
            f"/gamification/lecon/{lecon['id']}/verifier",
            headers=admin_headers,
            json={"etape": idx, "reponse": val_str},
        )
        assert r.status_code == 200
        assert r.json()["correct"] is True

    def test_calcul_outside_tolerance_is_wrong(self, client, admin_headers):
        lecon = next((l for l in LECONS
                      if any(s["type"] == "calcul" for s in l["etapes"])), None)
        assert lecon
        idx, step = next((i, s) for i, s in enumerate(lecon["etapes"])
                         if s["type"] == "calcul")
        far_value = step["bonne_reponse"] + step["tolerance"] * 100
        r = client.post(
            f"/gamification/lecon/{lecon['id']}/verifier",
            headers=admin_headers,
            json={"etape": idx, "reponse": far_value},
        )
        assert r.status_code == 200
        assert r.json()["correct"] is False

    def test_ordonner_correct(self, client, admin_headers):
        lecon = next((l for l in LECONS
                      if any(s["type"] == "ordonner" for s in l["etapes"])), None)
        if lecon is None:
            pytest.skip("No ordonner step")
        idx, step = next((i, s) for i, s in enumerate(lecon["etapes"])
                         if s["type"] == "ordonner")
        r = client.post(
            f"/gamification/lecon/{lecon['id']}/verifier",
            headers=admin_headers,
            json={"etape": idx, "reponse": step["ordre_correct"]},
        )
        assert r.status_code == 200
        assert r.json()["correct"] is True

    def test_ordonner_incorrect(self, client, admin_headers):
        lesson = next(l for l in LECONS if any(s["type"] == "ordonner" for s in l["etapes"]))
        idx, step = next((i, s) for i, s in enumerate(lesson["etapes"]) if s["type"] == "ordonner")
        wrong = list(step["ordre_correct"])
        wrong[0], wrong[1] = wrong[1], wrong[0]
        result = client.post(
            f"/gamification/lecon/{lesson['id']}/verifier",
            headers=admin_headers,
            json={"etape": idx, "reponse": wrong},
        )
        assert result.status_code == 200
        assert result.json()["correct"] is False

    def test_associer_correct(self, client, admin_headers):
        lecon = next((l for l in LECONS
                      if any(s["type"] == "associer" for s in l["etapes"])), None)
        if lecon is None:
            pytest.skip("No associer step")
        idx, step = next((i, s) for i, s in enumerate(lecon["etapes"])
                         if s["type"] == "associer")
        r = client.post(
            f"/gamification/lecon/{lecon['id']}/verifier",
            headers=admin_headers,
            json={"etape": idx, "reponse": step["paires"]},
        )
        assert r.status_code == 200
        assert r.json()["correct"] is True

    def test_associer_incorrect(self, client, admin_headers):
        lesson = next(l for l in LECONS if any(s["type"] == "associer" for s in l["etapes"]))
        idx, step = next((i, s) for i, s in enumerate(lesson["etapes"]) if s["type"] == "associer")
        pairs = [dict(pair) for pair in step["paires"]]
        pairs[0]["droite"], pairs[1]["droite"] = pairs[1]["droite"], pairs[0]["droite"]
        result = client.post(
            f"/gamification/lecon/{lesson['id']}/verifier",
            headers=admin_headers,
            json={"etape": idx, "reponse": pairs},
        )
        assert result.status_code == 200
        assert result.json()["correct"] is False

    def test_scenario_correct_and_incorrect(self, client, admin_headers):
        lesson = next(l for l in LECONS if any(s["type"] == "scenario" for s in l["etapes"]))
        idx, step = next((i, s) for i, s in enumerate(lesson["etapes"]) if s["type"] == "scenario")
        for answer, expected in ((step["bonne_reponse"], True), ((step["bonne_reponse"] + 1) % 4, False)):
            result = client.post(
                f"/gamification/lecon/{lesson['id']}/verifier",
                headers=admin_headers,
                json={"etape": idx, "reponse": answer},
            )
            assert result.status_code == 200
            assert result.json()["correct"] is expected

    def test_verifier_does_not_persist(self, client, auth_headers, db):
        from app.models import LeconProgression
        lecon = get_lecon_by_id(1)
        idx, step = next((i, s) for i, s in enumerate(lecon["etapes"])
                         if s["type"] == "qcm")
        client.post(
            "/gamification/lecon/1/verifier",
            headers=auth_headers,
            json={"etape": idx, "reponse": step["bonne_reponse"]},
        )
        from app.models import Utilisateur
        user = db.query(Utilisateur).filter(Utilisateur.email == "user@test.com").first()
        prog = db.query(LeconProgression).filter(
            LeconProgression.utilisateur_id == user.id,
            LeconProgression.lecon_id == 1,
        ).first()
        assert prog is None

    def test_verifier_on_carte_returns_400(self, client, auth_headers):
        lecon = get_lecon_by_id(1)
        idx = next(i for i, s in enumerate(lecon["etapes"]) if s["type"] == "carte")
        r = client.post(
            "/gamification/lecon/1/verifier",
            headers=auth_headers,
            json={"etape": idx, "reponse": 0},
        )
        assert r.status_code == 400

    def test_verifier_invalid_index_returns_400(self, client, auth_headers):
        r = client.post(
            "/gamification/lecon/1/verifier",
            headers=auth_headers,
            json={"etape": 999, "reponse": 0},
        )
        assert r.status_code == 400

    def test_verifier_uses_lesson_level_and_sequence_access_rules(self, client, auth_headers):
        locked_by_sequence = client.post(
            "/gamification/lecon/2/verifier",
            headers=auth_headers,
            json={"etape": 2, "reponse": 0},
        )
        locked_by_level = client.post(
            "/gamification/lecon/5/verifier",
            headers=auth_headers,
            json={"etape": 2, "reponse": 0},
        )
        assert locked_by_sequence.status_code == 400
        assert locked_by_level.status_code == 403


# =====================================================================
# POST /gamification/lecons/{id}/complete â€” extended
# =====================================================================

class TestCompleteLeconWithReponses:
    def test_all_correct_completes_with_full_xp(self, client, auth_headers):
        reponses = _build_all_correct_new(1)
        r = client.post(
            "/gamification/lecons/1/complete",
            headers=auth_headers,
            json={"reponses": reponses},
        )
        assert r.status_code == 200
        body = r.json()
        assert body["score"] == body["total"]
        assert body["xp_gagne"] == 10

    def test_score_below_66_pct_returns_400(self, client, auth_headers):
        lecon = get_lecon_by_id(1)
        q_steps = _question_steps(lecon)
        reponses = {str(i): _wrong_answer(s) for i, s in q_steps}
        r = client.post(
            "/gamification/lecons/1/complete",
            headers=auth_headers,
            json={"reponses": reponses},
        )
        assert r.status_code == 400

    def test_boss_threshold_is_75_pct_and_xp_is_doubled(self, client, auth_headers):
        """Boss leçon 4 requires 75 %. 6/8 = 75 % passes; 5/8 = 62.5 % fails."""
        for lesson_id in (1, 2, 3):
            assert client.post(
                f"/gamification/lecons/{lesson_id}/complete",
                headers=auth_headers,
            ).status_code == 200
        lecon = get_lecon_by_id(4)
        q_steps = _question_steps(lecon)
        assert len(q_steps) == 8

        # Build 6/8 correct (75 %) â€” should pass
        reponses_6 = {}
        for idx, (i, s) in enumerate(q_steps):
            reponses_6[str(i)] = _correct_answer(s) if idx < 6 else _wrong_answer(s)

        result = client.post(
            "/gamification/lecons/4/complete",
            headers=auth_headers,
            json={"reponses": reponses_6},
        )
        assert result.status_code == 200
        assert result.json()["score"] == 6
        assert result.json()["total"] == 8
        assert result.json()["xp_gagne"] == 70

    def test_boss_threshold_5_of_8_fails(self, client, auth_headers):
        """5/8 = 62.5 % < 75 % â†’ 400 for boss."""
        # First complete lessons 1-3 to unlock 4
        for lid in (1, 2, 3):
            client.post(f"/gamification/lecons/{lid}/complete", headers=auth_headers)

        lecon = get_lecon_by_id(4)
        q_steps = _question_steps(lecon)
        reponses_5 = {}
        for idx, (i, s) in enumerate(q_steps):
            reponses_5[str(i)] = _correct_answer(s) if idx < 5 else _wrong_answer(s)

        r = client.post(
            "/gamification/lecons/4/complete",
            headers=auth_headers,
            json={"reponses": reponses_5},
        )
        assert r.status_code == 400
        assert "75" in r.json()["detail"]

    def test_response_includes_explications(self, client, auth_headers):
        reponses = _build_all_correct_new(1)
        r = client.post(
            "/gamification/lecons/1/complete",
            headers=auth_headers,
            json={"reponses": reponses},
        )
        body = r.json()
        assert body["explications"] is not None
        assert len(body["explications"]) > 0
        for expl in body["explications"]:
            assert "enonce" in expl
            assert "bonne_reponse" in expl
            assert "explication" in expl

    def test_without_body_uses_full_xp(self, client, auth_headers):
        r = client.post("/gamification/lecons/1/complete", headers=auth_headers)
        assert r.status_code == 200
        body = r.json()
        assert body["xp_gagne"] == 10
        assert body["score"] is None
        assert body["explications"] is None

    def test_already_done_returns_400(self, client, auth_headers):
        client.post("/gamification/lecons/1/complete", headers=auth_headers)
        r = client.post("/gamification/lecons/1/complete", headers=auth_headers)
        assert r.status_code == 400


# =====================================================================
# GET /gamification/apports
# =====================================================================

class TestListApports:
    def test_returns_six_paliers(self, client, auth_headers):
        r = client.get("/gamification/apports", headers=auth_headers)
        assert r.status_code == 200
        assert len(r.json()) == 6

    def test_palier_shape(self, client, auth_headers):
        r = client.get("/gamification/apports", headers=auth_headers)
        for field in ("code", "libelle", "montant", "reclame", "eligible", "detail"):
            assert field in r.json()[0]

    def test_parcours_debutant_eligible_after_completion(self, client, auth_headers):
        for lid in (1, 2, 3, 4):
            client.post(f"/gamification/lecons/{lid}/complete", headers=auth_headers)
        r = client.get("/gamification/apports", headers=auth_headers)
        palier = next(p for p in r.json() if p["code"] == "PARCOURS_DEBUTANT")
        assert palier["eligible"] is True

    def test_list_apports_does_not_credit_capital(self, client, auth_headers, db):
        from app.models import Portefeuille, Utilisateur
        user = db.query(Utilisateur).filter(Utilisateur.email == "user@test.com").first()
        pf = db.query(Portefeuille).filter(Portefeuille.utilisateur_id == user.id).first()
        solde_before = float(pf.solde)
        client.get("/gamification/apports", headers=auth_headers)
        db.refresh(pf)
        assert float(pf.solde) == solde_before


# =====================================================================
# GET /gamification/progress â€” parcours_courant and other fields
# =====================================================================

class TestProgressFields:
    def test_progress_has_parcours_courant(self, client, auth_headers):
        r = client.get("/gamification/progress", headers=auth_headers)
        body = r.json()
        assert "parcours_courant" in body
        assert body["parcours_courant"] == "DEBUTANT"

    def test_parcours_courant_matches_niveau(self, client, db):
        from app.models import Utilisateur
        from app.models.enums import Niveau
        payload = {"nom": "Expert User", "email": "expert@test.com", "mot_de_passe": "password123"}
        client.post("/auth/register", json=payload)
        user = db.query(Utilisateur).filter(Utilisateur.email == "expert@test.com").first()
        user.niveau = Niveau.EXPERT
        db.commit()
        r = client.post("/auth/login",
                        data={"username": "expert@test.com", "password": "password123"})
        token = r.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        r = client.get("/gamification/progress", headers=headers)
        assert r.json()["parcours_courant"] == "EXPERT"

    def test_progress_has_prenom(self, client, auth_headers):
        r = client.get("/gamification/progress", headers=auth_headers)
        assert r.json()["prenom"] == "Test"

    def test_progress_has_rang_boundaries(self, client, auth_headers):
        body = client.get("/gamification/progress", headers=auth_headers).json()
        for field in ("xp_debut_rang", "xp_rang_suivant", "rang_suivant"):
            assert field in body

    def test_progress_top_rank_has_null_next(self, client, auth_headers, db):
        from app.models import Utilisateur
        user = db.query(Utilisateur).filter(Utilisateur.email == "user@test.com").first()
        user.xp_total = 9999
        db.commit()
        r = client.get("/gamification/progress", headers=auth_headers)
        body = r.json()
        assert body["xp_rang"] == "StratÃ¨ge"
        assert body["rang_suivant"] is None
        assert body["xp_rang_suivant"] is None

    def test_intermediaire_can_start_lesson_5_without_debutant(self, client, db):
        """
        An INTERMEDIAIRE user can start (GET) lesson 5 without having done
        any DEBUTANT lesson. Sequential locking is per-parcours only.
        """
        from app.models import Utilisateur
        from app.models.enums import Niveau
        payload = {"nom": "Inter2 User", "email": "inter2@test.com", "mot_de_passe": "password123"}
        client.post("/auth/register", json=payload)
        user = db.query(Utilisateur).filter(Utilisateur.email == "inter2@test.com").first()
        user.niveau = Niveau.INTERMEDIAIRE
        db.commit()
        r = client.post("/auth/login",
                        data={"username": "inter2@test.com", "password": "password123"})
        token = r.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        # Should succeed without completing any DEBUTANT lesson
        r = client.get("/gamification/lecon/5", headers=headers)
        assert r.status_code == 200

    def test_debutant_user_gets_403_on_intermediaire_lesson(self, client, auth_headers):
        r = client.get("/gamification/lecon/5", headers=auth_headers)
        assert r.status_code == 403

    def test_debutant_parcours_still_accessible_for_intermediaire(self, client, db):
        """INTERMEDIAIRE user can still access DEBUTANT for revision."""
        from app.models import Utilisateur
        from app.models.enums import Niveau
        payload = {"nom": "Rev User", "email": "rev@test.com", "mot_de_passe": "password123"}
        client.post("/auth/register", json=payload)
        user = db.query(Utilisateur).filter(Utilisateur.email == "rev@test.com").first()
        user.niveau = Niveau.INTERMEDIAIRE
        db.commit()
        r = client.post("/auth/login",
                        data={"username": "rev@test.com", "password": "password123"})
        token = r.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        r = client.get("/gamification/lecon/1", headers=headers)
        assert r.status_code == 200
