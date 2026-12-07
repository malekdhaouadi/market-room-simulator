from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    DATABASE_URL: str = "postgresql+psycopg2://pif:pif_password@localhost:5432/pif_db"
    SECRET_KEY: str = "dev-secret-change-me"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    FERNET_KEY: str = ""

    # Sécurité
    RATE_LIMIT_ENABLED: bool = True
    ALLOWED_ORIGINS: str = "http://localhost:3000,http://localhost:5173,http://localhost:8501"


settings = Settings()