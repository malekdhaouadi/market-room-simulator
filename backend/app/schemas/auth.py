from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


class RegisterRequest(BaseModel):
    nom: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    mot_de_passe: str = Field(..., min_length=8, max_length=72)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    id: int
    nom: str
    email: EmailStr
    role: str
    niveau: str
    actif: bool
    date_creation: datetime

    model_config = {"from_attributes": True}