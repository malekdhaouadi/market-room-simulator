from datetime import datetime

from pydantic import BaseModel


class ActifResponse(BaseModel):
    id: int
    symbole: str
    nom: str
    type: str

    model_config = {"from_attributes": True}


class CandleResponse(BaseModel):
    date: datetime
    ouverture: float | None
    haut: float | None
    bas: float | None
    cloture: float | None
    volume: int | None

    model_config = {"from_attributes": True}


class QuoteResponse(BaseModel):
    symbole: str
    prix: float
    source: str
    timestamp: datetime


class HistoryResponse(BaseModel):
    symbole: str
    period: str
    count: int
    candles: list[CandleResponse]