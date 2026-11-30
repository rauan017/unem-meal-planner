from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    APP_NAME: str = "UNEM Meal Planner API"
    DATABASE_URL: str = "sqlite:///./unem.db"
    SECRET_KEY: str = "unem-diploma-project-secret-key-2026"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440

    class Config:
        env_file = ".env"


settings = Settings()
