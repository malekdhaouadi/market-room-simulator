from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.models import (
    Assure,
    ContratAssurance,
    ExplicationActuarielle,
    PredictionActuarielle,
    Sinistre,
    Utilisateur,
)
from app.models.enums import (
    Sexe,
    SituationFamiliale,
    StatutSinistre,
    TypeAssurance,
)
from app.schemas.assurance import (
    AssureResponse,
    ContratResponse,
    RentabiliteResponse,
    ShapFeature,
    SinistreResponse,
    StatsAssuranceResponse,
)
# Tarification sur données réelles (freMTPL2, INSEE, France Assureurs) : voir tarification.py
from app.services.tarification import (  # noqa: F401  (réexportés pour compatibilité)
    FRAIS_PCT,
    MARGE_PCT,
    compute_prime,
    references,
)

MODEL_NAME = "Tarification sur données réelles (voir tarification.py)"

# Caractéristiques propres à chaque produit, enregistrées avec le contrat
DETAILS_CONTRAT = (
    "bonus_malus", "puissance_vehicule", "age_vehicule", "carburant", "zone", "region",
    "type_logement", "capital_deces",
)


def _details(payload) -> dict:
    return {k: getattr(payload, k, None) for k in DETAILS_CONTRAT}


# ----------------------------------------------------------------------
# Seed
# ----------------------------------------------------------------------
ASSURES_SEED = [
    {"nom": "Alice Martin", "age": 28, "sexe": Sexe.F, "profession_risque": False,
     "situation_familiale": SituationFamiliale.MARIE, "revenu_annuel": 45000.0},
    {"nom": "Bob Durand", "age": 22, "sexe": Sexe.M, "profession_risque": False,
     "situation_familiale": SituationFamiliale.CELIBATAIRE, "revenu_annuel": 8000.0},
    {"nom": "Claire Petit", "age": 55, "sexe": Sexe.F, "profession_risque": True,
     "situation_familiale": SituationFamiliale.DIVORCE, "revenu_annuel": 80000.0},
]


def seed_assures(db: Session) -> int:
    if db.query(Assure).count() > 0:
        return 0
    admin = db.query(Utilisateur).order_by(Utilisateur.id).first()
    if not admin:
        return 0
    for a in ASSURES_SEED:
        db.add(Assure(utilisateur_id=admin.id, **a))
    db.commit()
    return len(ASSURES_SEED)


# ----------------------------------------------------------------------
# API métier
# ----------------------------------------------------------------------
def _ensure_owner(assure: Assure, user: Utilisateur) -> None:
    if assure.utilisateur_id != user.id:
        raise HTTPException(404, f"Assuré {assure.id} introuvable")


def create_assure(db: Session, user: Utilisateur, payload) -> AssureResponse:
    a = Assure(
        utilisateur_id=user.id,
        nom=payload.nom,
        age=payload.age,
        sexe=Sexe(payload.sexe),
        profession_risque=payload.profession_risque,
        situation_familiale=SituationFamiliale(payload.situation_familiale),
        revenu_annuel=Decimal(str(payload.revenu_annuel)),
    )
    db.add(a)
    db.commit()
    db.refresh(a)
    return AssureResponse.model_validate(a)


def list_assures(db: Session, user: Utilisateur) -> list[AssureResponse]:
    rows = db.query(Assure).filter(Assure.utilisateur_id == user.id).order_by(Assure.id).all()
    return [AssureResponse.model_validate(a) for a in rows]


def create_contrat(db: Session, user: Utilisateur, payload) -> ContratResponse:
    assure = db.query(Assure).filter(Assure.id == payload.assure_id).first()
    if not assure:
        raise HTTPException(404, f"Assuré {payload.assure_id} introuvable")
    _ensure_owner(assure, user)

    type_assurance = TypeAssurance(payload.type_assurance)
    details = _details(payload)
    result = compute_prime(
        type_assurance, assure.age,
        duree_mois=payload.duree_mois,
        franchise=payload.franchise,
        details=details,
    )

    contrat = ContratAssurance(
        assure_id=assure.id,
        type_assurance=type_assurance,
        duree_mois=payload.duree_mois,
        **{k: v for k, v in details.items() if v is not None},
        garanties=payload.garanties,
        franchise=Decimal(str(payload.franchise)),
        prime_annuelle=Decimal(str(round(result["prime_commerciale"], 2))),
    )
    db.add(contrat)
    db.flush()

    pred = PredictionActuarielle(
        contrat_id=contrat.id,
        probabilite_sinistre=Decimal(str(round(result["probabilite_sinistre"], 4))),
        severite_estimee=Decimal(str(round(result["severite_estimee"], 2))),
        prime_pure=Decimal(str(round(result["prime_pure"], 2))),
        prime_commerciale=Decimal(str(round(result["prime_commerciale"], 2))),
        marge_estimee=Decimal(str(round(result["marge_estimee"], 2))),
        modele=result["modele"][:120],
    )
    db.add(pred)
    db.flush()

    for var, contrib, _val in result["shap"]:
        db.add(ExplicationActuarielle(
            prediction_id=pred.id,
            variable=var,
            contribution=Decimal(str(round(contrib, 6))),
        ))

    db.commit()
    db.refresh(contrat)
    return _to_contrat_response(contrat, pred, result["shap"], result["avertissement"])


def list_contrats(db: Session, user: Utilisateur) -> list[ContratResponse]:
    rows = (
        db.query(ContratAssurance)
        .options(
            joinedload(ContratAssurance.assure),
            joinedload(ContratAssurance.predictions),
        )
        .join(Assure, Assure.id == ContratAssurance.assure_id)
        .filter(Assure.utilisateur_id == user.id)
        .order_by(ContratAssurance.id.desc())
        .all()
    )
    return [_to_contrat_response(c) for c in rows]


def get_contrat_or_404(db: Session, user: Utilisateur, contrat_id: int) -> ContratAssurance:
    c = (
        db.query(ContratAssurance)
        .options(joinedload(ContratAssurance.assure), joinedload(ContratAssurance.predictions))
        .filter(ContratAssurance.id == contrat_id)
        .first()
    )
    if not c:
        raise HTTPException(404, f"Contrat {contrat_id} introuvable")
    _ensure_owner(c.assure, user)
    return c


def declare_sinistre(db: Session, user: Utilisateur, contrat_id: int, payload) -> SinistreResponse:
    contrat = get_contrat_or_404(db, user, contrat_id)
    if not contrat.actif:
        raise HTTPException(400, "Contrat inactif, impossible de déclarer un sinistre")

    s = Sinistre(
        contrat_id=contrat.id,
        type_sinistre=payload.type_sinistre,
        montant=Decimal(str(payload.montant)),
        description=payload.description,
        statut=StatutSinistre.DECLARE,
    )
    db.add(s)
    db.commit()
    db.refresh(s)
    return SinistreResponse.model_validate(s)


def list_sinistres(db: Session, user: Utilisateur, contrat_id: int) -> list[SinistreResponse]:
    contrat = get_contrat_or_404(db, user, contrat_id)
    rows = (
        db.query(Sinistre)
        .filter(Sinistre.contrat_id == contrat.id)
        .order_by(Sinistre.date_survenance.desc())
        .all()
    )
    return [SinistreResponse.model_validate(s) for s in rows]


def rentabilite(db: Session, user: Utilisateur, contrat_id: int) -> RentabiliteResponse:
    contrat = get_contrat_or_404(db, user, contrat_id)
    pred = contrat.predictions[-1] if contrat.predictions else None

    # Somme des sinistres
    declares = (
        db.query(func.coalesce(func.sum(Sinistre.montant), 0))
        .filter(Sinistre.contrat_id == contrat.id, Sinistre.statut != StatutSinistre.REJETE)
        .scalar()
    )
    payes = (
        db.query(func.coalesce(func.sum(Sinistre.montant), 0))
        .filter(Sinistre.contrat_id == contrat.id, Sinistre.statut == StatutSinistre.INDEMNISE)
        .scalar()
    )
    nb = db.query(func.count(Sinistre.id)).filter(Sinistre.contrat_id == contrat.id).scalar() or 0

    prime = float(contrat.prime_annuelle)
    declares_f = float(declares)
    payes_f = float(payes)
    ratio = declares_f / prime if prime > 0 else 0.0
    profit = prime - declares_f

    if ratio < 0.5:
        interpretation = f"Contrat très rentable (ratio S/P = {ratio:.0%})"
    elif ratio < 1.0:
        interpretation = f"Contrat rentable (ratio S/P = {ratio:.0%})"
    elif ratio < 1.5:
        interpretation = f"Contrat à surveiller (ratio S/P = {ratio:.0%})"
    else:
        interpretation = f"Contrat déficitaire (ratio S/P = {ratio:.0%})"

    return RentabiliteResponse(
        contrat_id=contrat.id,
        prime_annuelle=round(prime, 2),
        prime_pure=round(float(pred.prime_pure), 2) if pred else 0.0,
        marge_estimee=round(float(pred.marge_estimee), 2) if pred else 0.0,
        sinistres_total_declares=round(declares_f, 2),
        sinistres_total_payes=round(payes_f, 2),
        nb_sinistres=nb,
        ratio_sinistralite=round(ratio, 3),
        profit_estime=round(profit, 2),
        interpretation=interpretation,
    )


def stats_globales(db: Session, user: Utilisateur) -> StatsAssuranceResponse:
    assures = db.query(Assure).filter(Assure.utilisateur_id == user.id).all()
    assure_ids = [a.id for a in assures]

    contrats = (
        db.query(ContratAssurance)
        .filter(ContratAssurance.assure_id.in_(assure_ids) if assure_ids else False)
        .all()
    )
    contrat_ids = [c.id for c in contrats]

    primes_total = sum(float(c.prime_annuelle) for c in contrats)
    sinistres = (
        db.query(Sinistre)
        .filter(Sinistre.contrat_id.in_(contrat_ids) if contrat_ids else False)
        .all()
    )
    declares = sum(float(s.montant) for s in sinistres if s.statut != StatutSinistre.REJETE)
    payes = sum(float(s.montant) for s in sinistres if s.statut == StatutSinistre.INDEMNISE)

    marges = (
        db.query(func.coalesce(func.sum(PredictionActuarielle.marge_estimee), 0))
        .filter(PredictionActuarielle.contrat_id.in_(contrat_ids) if contrat_ids else False)
        .scalar()
    )

    repartition: dict[str, dict] = {}
    for c in contrats:
        k = c.type_assurance.value
        if k not in repartition:
            repartition[k] = {"type": k, "nb_contrats": 0, "prime_moyenne": 0.0, "_sum": 0.0}
        repartition[k]["nb_contrats"] += 1
        repartition[k]["_sum"] += float(c.prime_annuelle)

    for k, v in repartition.items():
        v["prime_moyenne"] = round(v.pop("_sum") / v["nb_contrats"], 2) if v["nb_contrats"] else 0.0

    return StatsAssuranceResponse(
        nb_assures=len(assures),
        nb_contrats=len(contrats),
        primes_collectees_total=round(primes_total, 2),
        sinistres_declares_total=round(declares, 2),
        sinistres_payes_total=round(payes, 2),
        ratio_sinistralite_global=round(declares / primes_total, 3) if primes_total else 0.0,
        marge_estimee_totale=round(float(marges), 2),
        repartition_par_type=list(repartition.values()),
    )


def _to_contrat_response(
    c: ContratAssurance,
    pred: PredictionActuarielle | None = None,
    shap_pairs: list | None = None,
    avertissement: str | None = None,
) -> ContratResponse:
    if pred is None:
        pred = c.predictions[-1] if c.predictions else None

    explications: list[ShapFeature] = []
    if pred is not None:
        if shap_pairs is not None:
            explications = [
                ShapFeature(variable=v, contribution=round(cv, 6),
                            valeur=round(val, 4) if isinstance(val, float) else val)
                for v, cv, val in shap_pairs
            ]
        else:
            explications = [
                ShapFeature(variable=e.variable, contribution=float(e.contribution), valeur=0.0)
                for e in pred.explications
            ]

    return ContratResponse(
        id=c.id,
        assure_id=c.assure_id,
        assure_nom=c.assure.nom,
        type_assurance=c.type_assurance.value,
        duree_mois=c.duree_mois,
        garanties=c.garanties,
        franchise=float(c.franchise),
        prime_annuelle=float(c.prime_annuelle),
        date_debut=c.date_debut,
        actif=c.actif,
        probabilite_sinistre=round(float(pred.probabilite_sinistre), 4) if pred else 0.0,
        severite_estimee=round(float(pred.severite_estimee), 2) if pred else 0.0,
        prime_pure=round(float(pred.prime_pure), 2) if pred else 0.0,
        marge_estimee=round(float(pred.marge_estimee), 2) if pred else 0.0,
        modele=pred.modele if pred else MODEL_NAME,
        explications=explications,
        avertissement=avertissement or (
            "Prime calculée sur données réelles (fréquence x coût moyen + chargement de 25 %). "
            "Ne remplace pas un tarif réglementaire."
        ),
    )

def simuler(db: Session, payload) -> dict:
    """Calcule une prime sans rien enregistrer (page de simulation)."""
    return compute_prime(
        TypeAssurance(payload.type_assurance), payload.age,
        duree_mois=payload.duree_mois,
        franchise=payload.franchise,
        details=_details(payload),
    )


def update_sinistre_statut(
    db: Session, user: Utilisateur, sinistre_id: int, new_statut: str
) -> SinistreResponse:
    sinistre = (
        db.query(Sinistre)
        .options(joinedload(Sinistre.contrat).joinedload(ContratAssurance.assure))
        .filter(Sinistre.id == sinistre_id)
        .first()
    )
    if not sinistre:
        raise HTTPException(404, f"Sinistre {sinistre_id} introuvable")
    _ensure_owner(sinistre.contrat.assure, user)

    try:
        sinistre.statut = StatutSinistre(new_statut)
    except ValueError:
        raise HTTPException(
            400,
            f"Statut invalide : {new_statut}. "
            f"Choix : DECLARE, EN_COURS, INDEMNISE, REJETE",
        )

    db.commit()
    db.refresh(sinistre)
    return SinistreResponse.model_validate(sinistre)

def provisionnement(db: Session, user: Utilisateur) -> dict:
    """
    Provisionnement actuariel :
    - pertes attendues sur contrats actifs (prime pure cumulée)
    - sinistres déclarés non encore payés (DECLARE ou EN_COURS)
    """
    assures = db.query(Assure).filter(Assure.utilisateur_id == user.id).all()
    if not assures:
        return {
            "nb_contrats_actifs": 0,
            "prime_pure_totale": 0.0,
            "sinistres_declares_non_payes": 0.0,
            "provision_totale": 0.0,
            "par_type": [],
            "avertissement": "Aucun assuré enregistré.",
        }

    assure_ids = [a.id for a in assures]
    contrats = (
        db.query(ContratAssurance)
        .options(
            joinedload(ContratAssurance.predictions),
            joinedload(ContratAssurance.sinistres),
        )
        .filter(
            ContratAssurance.assure_id.in_(assure_ids),
            ContratAssurance.actif.is_(True),
        )
        .all()
    )

    if not contrats:
        return {
            "nb_contrats_actifs": 0,
            "prime_pure_totale": 0.0,
            "sinistres_declares_non_payes": 0.0,
            "provision_totale": 0.0,
            "par_type": [],
            "avertissement": "Aucun contrat actif.",
        }

    # Agrégation par type
    par_type_dict: dict[str, dict] = {}
    total_prime_pure = 0.0
    total_non_payes = 0.0

    for c in contrats:
        k = c.type_assurance.value
        if k not in par_type_dict:
            par_type_dict[k] = {
                "type_assurance": k,
                "nb_contrats_actifs": 0,
                "prime_pure_totale": 0.0,
                "sinistres_declares_non_payes": 0.0,
            }

        par_type_dict[k]["nb_contrats_actifs"] += 1

        # Prime pure annuelle du contrat (dernière prédiction)
        if c.predictions:
            pp = float(c.predictions[-1].prime_pure)
            par_type_dict[k]["prime_pure_totale"] += pp
            total_prime_pure += pp

        # Sinistres déclarés non payés
        for s in c.sinistres:
            if s.statut in (StatutSinistre.DECLARE, StatutSinistre.EN_COURS):
                montant = float(s.montant)
                par_type_dict[k]["sinistres_declares_non_payes"] += montant
                total_non_payes += montant

    items = []
    for v in par_type_dict.values():
        v["prime_pure_totale"] = round(v["prime_pure_totale"], 2)
        v["sinistres_declares_non_payes"] = round(v["sinistres_declares_non_payes"], 2)
        v["provision_totale"] = round(
            v["prime_pure_totale"] + v["sinistres_declares_non_payes"], 2
        )
        items.append(v)

    return {
        "nb_contrats_actifs": len(contrats),
        "prime_pure_totale": round(total_prime_pure, 2),
        "sinistres_declares_non_payes": round(total_non_payes, 2),
        "provision_totale": round(total_prime_pure + total_non_payes, 2),
        "par_type": items,
        "avertissement": (
            "Provisionnement pédagogique : pertes attendues sur contrats actifs "
            "(prime pure cumulée) + sinistres déclarés non payés. "
            "N'intègre pas les provisions mathématiques de long terme."
        ),
    }