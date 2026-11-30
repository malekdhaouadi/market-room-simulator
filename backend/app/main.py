from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

# Cet import est INDISPENSABLE : il charge tous les modèles (donc toutes les tables)
# sur Base.metadata. Sans lui, create_all() ne crée rien.
from app import models  # noqa: F401
from app.database import Base, SessionLocal, engine, get_db
from app.routers import auth, market, orders, portfolio, risk, ai, stress, admin
from app.services.market import seed_default_assets
from app.services.stress import seed_stress_data


@asynccontextmanager
async def lifespan(app: FastAPI):
    # 1. Crée les tables si elles n'existent pas (dev uniquement)
    Base.metadata.create_all(bind=engine)

    # 2. Seed des données de référence (idempotent : ne réinsère pas si déjà présent)
    db = SessionLocal()
    try:
        added_assets = seed_default_assets(db)
        added_stress = seed_stress_data(db)
        if added_assets:
            print(f"[startup] {added_assets} actifs par défaut ajoutés")
        if added_stress:
            print(f"[startup] {added_stress} entrées stress ajoutées")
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
    allow_origins=["*"],  # à restreindre à l'URL du frontend en prod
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
app.include_router(admin.router, prefix="/admin", tags=["Administration"])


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