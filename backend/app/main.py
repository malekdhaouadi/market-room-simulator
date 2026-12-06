from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi.errors import RateLimitExceeded
from sqlalchemy import text
from sqlalchemy.orm import Session

from app import models  # noqa: F401
from app.config import settings
from app.core.limiter import limiter
from app.database import Base, SessionLocal, engine, get_db
from app.routers import auth, market, orders, portfolio, risk, ai, stress, admin, assurance, me, gamification
from app.services.market import seed_default_assets
from app.services.stress import seed_stress_data
from app.services.assurance import seed_assures


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        added_assets = seed_default_assets(db)
        added_stress = seed_stress_data(db)
        added_assures = seed_assures(db)
        if added_assets:
            print(f"[startup] {added_assets} actifs ajoutés")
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

# Rate limiting
app.state.limiter = limiter


@app.exception_handler(RateLimitExceeded)
async def rate_limit_handler(request: Request, exc: RateLimitExceeded):
    return JSONResponse(
        status_code=429,
        content={
            "detail": "Trop de requêtes. Réessayez dans quelques secondes.",
            "limit": str(exc.detail),
        },
    )


# CORS restreint depuis env
allowed_origins = [o.strip() for o in settings.ALLOWED_ORIGINS.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)


# Security headers
@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
    return response


# Routers
app.include_router(auth.router,      prefix="/auth",      tags=["Authentification"])
app.include_router(market.router,    prefix="/market",    tags=["Marché"])
app.include_router(orders.router,    prefix="/orders",    tags=["Ordres"])
app.include_router(portfolio.router, prefix="/portfolio", tags=["Portefeuille"])
app.include_router(risk.router,      prefix="/risk",      tags=["Risque"])
app.include_router(ai.router,        prefix="/ai",        tags=["IA"])
app.include_router(stress.router,    prefix="/stress",    tags=["Stress testing"])
app.include_router(assurance.router, prefix="/assurance", tags=["Assurance"])
app.include_router(admin.router,     prefix="/admin",     tags=["Administration"])
app.include_router(me.router, prefix="/me", tags=["RGPD"])
app.include_router(gamification.router, prefix="/gamification", tags=["Gamification"])

@app.get("/health", tags=["Santé"])
def health():
    return {"status": "ok"}


@app.get("/health/db", tags=["Santé"])
def health_db(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"db": "ok"}