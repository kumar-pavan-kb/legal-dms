import os

from dotenv import load_dotenv

# Load values from .env into the process environment
load_dotenv()


def database_url_for_asyncpg() -> str:
    """Return DATABASE_URL in the SQLAlchemy URL format for asyncpg."""
    url = os.getenv("DATABASE_URL")
    if not url:
        raise RuntimeError("DATABASE_URL must be defined in the .env file")

    if url.startswith("postgresql://"):
        return url.replace("postgresql://", "postgresql+asyncpg://", 1)
    return url
