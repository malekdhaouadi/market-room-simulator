from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

# Cet import est INDISPENSABLE : il charge tous les modèles (donc toutes les tables)
# sur Base.metadata. Sans lui, create_all() ne crée rien.
from app import models  # noqa: F401
from app.database import Base, engine, get_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    # En dev : crée les tables au démarrage si elles n'existent pas.
    # Plus tard, on remplacera par Alembic pour les migrations.
    Base.metadata.create_all(bind=engine)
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
# Décommente au fur et à mesure que tu crées les fichiers dans app/routers/.
# Chaque router doit exposer un objet `router = APIRouter()`.
# ---------------------------------------------------------------------------
# from app.routers import auth, market, orders, portfolio, risk, ai, stress, admin
from app.routers import auth
app.include_router(auth.router,      prefix="/auth",      tags=["Authentification"])
# app.include_router(market.router,    prefix="/market",    tags=["Marché"])
# app.include_router(orders.router,    prefix="/orders",    tags=["Ordres"])
# app.include_router(portfolio.router, prefix="/portfolio", tags=["Portefeuille"])
# app.include_router(risk.router,      prefix="/risk",      tags=["Risque"])
# app.include_router(ai.router,        prefix="/ai",        tags=["IA"])
# app.include_router(stress.router,    prefix="/stress",    tags=["Stress testing"])
# app.include_router(admin.router,     prefix="/admin",     tags=["Administration"])


# ---------------------------------------------------------------------------
# Health checks (utiles pour le docker-compose et la démo)
# ---------------------------------------------------------------------------
@app.get("/health", tags=["Santé"])
def health():
    return {"status": "ok"}


@app.get("/health/db", tags=["Santé"])
def health_db(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"db": "ok"}