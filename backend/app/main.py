from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import inspect, text
from sqlalchemy.orm import Session
from app import models  # noqa: F401
from app.database import Base, SessionLocal, engine, get_db
from app.routers import auth, market, orders, portfolio, risk, ai, stress, admin, assurance, gamification
from app.services.assurance import seed_assures
from app.services.market import seed_default_assets
from app.services.stress import seed_stress_data
from app.services.assurance import seed_assures


def _ensure_columns() -> None:
    """Ajoute aux bases existantes les colonnes créées après coup (pas d'outil de migration)."""
    cols = {c["name"] for c in inspect(engine).get_columns("transaction_ordre")}
    if "taux_change" not in cols:
        with engine.begin() as conn:
            conn.execute(text("ALTER TABLE transaction_ordre ADD COLUMN taux_change NUMERIC(18, 8) DEFAULT 1"))
    nouvelles = {
        "bonus_malus": "INTEGER", "puissance_vehicule": "INTEGER", "age_vehicule": "INTEGER",
        "carburant": "VARCHAR(10)", "zone": "VARCHAR(2)", "region": "VARCHAR(4)",
        "type_logement": "VARCHAR(12)", "capital_deces": "NUMERIC(14, 2)",
    }
    # Module formation (Malek) : colonnes de progression de l'utilisateur
    cols = {c["name"] for c in inspect(engine).get_columns("utilisateur")}
    with engine.begin() as conn:
        for nom, sql in {
            "xp_total": "INTEGER NOT NULL DEFAULT 0",
            "serie_actuelle": "INTEGER NOT NULL DEFAULT 0",
            "dernier_login": "TIMESTAMP",
        }.items():
            if nom not in cols:
                conn.execute(text(f"ALTER TABLE utilisateur ADD COLUMN {nom} {sql}"))
    # Niveaux du module formation : DEBUTANT / INTERMEDIAIRE / EXPERT (PostgreSQL)
    if engine.dialect.name == "postgresql":
        with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as conn:
            for valeur in ("INTERMEDIAIRE", "EXPERT"):
                conn.execute(text(f"ALTER TYPE niveau_enum ADD VALUE IF NOT EXISTS '{valeur}'"))

    cols = {c["name"] for c in inspect(engine).get_columns("contrat_assurance")}
    with engine.begin() as conn:
        for nom, sql in nouvelles.items():
            if nom not in cols:
                conn.execute(text(f"ALTER TABLE contrat_assurance ADD COLUMN {nom} {sql}"))


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    _ensure_columns()
    db = SessionLocal()
    try:
        added_assets = seed_default_assets(db)
        added_stress = seed_stress_data(db)
        added_assures = seed_assures(db) 
        if added_assets:
            print(f"[startup] {added_assets} actifs par défaut ajoutés")
        if added_stress:
            print(f"[startup] {added_stress} entrées stress ajoutées")
        if added_assures:
            print(f"[startup] {added_assures} assurés ajoutés")
    finally:
        db.close()

    yield


app = FastAPI(
    title="Simulateur de salle de marché",
    description="API du projet PIF : trading virtuel, IA et stress testing.",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    # Point mineur C : seul le site local de Kairo peut appeler l'API
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Routers
# ---------------------------------------------------------------------------
app.include_router(auth.router,      prefix="/auth",      tags=["Authentification"])
app.include_router(market.router,    prefix="/market",    tags=["Marché"])
app.include_router(orders.router,    prefix="/orders",    tags=["Ordres"])
app.include_router(portfolio.router, prefix="/portfolio", tags=["Portefeuille"])
app.include_router(risk.router,      prefix="/risk",      tags=["Risque"])
app.include_router(ai.router,        prefix="/ai",        tags=["IA"])
app.include_router(stress.router,    prefix="/stress",    tags=["Stress testing"])
app.include_router(assurance.router, prefix="/assurance", tags=["Assurance"])
app.include_router(admin.router, prefix="/admin", tags=["Administration"])
app.include_router(gamification.router, prefix="/gamification", tags=["Formation"])


# ---------------------------------------------------------------------------
# Health checks
# ---------------------------------------------------------------------------
@app.get("/health", tags=["Santé"])
def health():
    return {"status": "ok"}


@app.get("/health/db", tags=["Santé"])
def health_db(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"db": "ok"}