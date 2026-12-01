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

class IndicatorPoint(BaseModel):
    date: datetime
    valeur: float | None


class BollingerPoint(BaseModel):
    date: datetime
    haut: float | None
    milieu: float | None
    bas: float | None


class IndicatorsResponse(BaseModel):
    symbole: str
    period: str
    ma20: list[IndicatorPoint]
    ma50: list[IndicatorPoint]
    rsi14: list[IndicatorPoint]
    macd: list[IndicatorPoint]
    macd_signal: list[IndicatorPoint]
    bollinger: list[BollingerPoint]