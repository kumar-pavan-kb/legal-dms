from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy import text

# Import routers
from app.api.v1 import auth, documents

# Import core infrastructure
from app.core.database import engine
from app.models.base import Base
from app.services.minio_service import ensure_bucket_exists


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Verify DB connection and auto-create tables
    async with engine.begin() as connection:
        await connection.execute(text("SELECT 1"))
        await connection.run_sync(Base.metadata.create_all)
        print("🟢 Database connected and tables verified!")

    # Verify SeaweedFS S3 bucket exists
    await ensure_bucket_exists()
    print("🟢 SeaweedFS storage bucket verified!")

    try:
        yield
    finally:
        await engine.dispose()
        print("🔴 Database connection safely closed.")


app = FastAPI(
    title="Legal DMS API",
    description="Asynchronous legal document management backend.",
    lifespan=lifespan,
)

# Register endpoints
app.include_router(documents.router, prefix="/api/v1/documents")
app.include_router(auth.router, prefix="/api/v1")


@app.get("/")
async def root():
    return {"status": "Legal DMS API is running"}
