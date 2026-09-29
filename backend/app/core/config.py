from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Database
    DATABASE_URL: str

    # Authentication credentials for the UI login
    AUTH_USERNAME: str = "pavan"
    AUTH_PASSWORD_HASH: str = (
        "$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeG6Lruj3vjIQqiRQYq"
    )

    # JWT Token settings
    secret_key: str = "my-super-secret-jwt-key-for-development"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 480

    class Config:
        env_file = ".env"
        extra = "ignore"  # Prevents crashes when reading extra .env variables


settings = Settings()  # type: ignore[call-arg]


# Restored as a function to resolve the TypeError in database.py
def database_url_for_asyncpg() -> str:
    return settings.DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://")
