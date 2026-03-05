from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    APP_NAME: str = "TwinBPM Governance Platform"
    VERSION: str = "0.1.0"
    ENVIRONMENT: str = "development"

    DATABASE_URL: str = "postgresql+asyncpg://bpm:change-me@localhost:5432/twinbpm"
    REDIS_URL: str = "redis://localhost:6379/0"

    # JWT (for future auth)
    SECRET_KEY: str = "dev-secret-key-change-in-production"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    class Config:
        env_file = ".env"


settings = Settings()
