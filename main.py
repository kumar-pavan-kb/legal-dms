"""FastAPI entry point for the legal document management service.

Install the dependencies with:
	pip install fastapi uvicorn sqlalchemy asyncpg python-dotenv

Create a .env file containing, for example:
	DATABASE_URL=postgresql://user:password@localhost:5432/legal_dms
"""

from contextlib import asynccontextmanager
import os

from dotenv import load_dotenv
from fastapi import FastAPI
from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
	AsyncEngine,
	AsyncSession,
	async_sessionmaker,
	create_async_engine,
)


# Load values from .env into the process environment before reading the
# database setting. This keeps secrets and local configuration out of code.
load_dotenv()


def database_url_for_asyncpg() -> str:
	"""Return DATABASE_URL in the SQLAlchemy URL format for asyncpg."""
	url = os.getenv("DATABASE_URL")
	if not url:
		raise RuntimeError("DATABASE_URL must be defined in the .env file")

	# A normal PostgreSQL URL does not name its driver. Add asyncpg so
	# SQLAlchemy uses its asynchronous PostgreSQL implementation.
	if url.startswith("postgresql://"):
		return url.replace("postgresql://", "postgresql+asyncpg://", 1)
	return url


# These shared objects are created during startup and cleaned up at shutdown.
# Keeping them here makes them available to future database dependencies.
engine: AsyncEngine | None = None
session_factory: async_sessionmaker[AsyncSession] | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
	"""Manage database resources for the entire application lifetime.

	Code before ``yield`` runs once during startup. Code after ``yield`` runs
	during shutdown, ensuring the connection pool is closed cleanly.
	"""
	global engine, session_factory

	# Create the asynchronous engine and a factory for request-level sessions.
	engine = create_async_engine(database_url_for_asyncpg(), pool_pre_ping=True)
	session_factory = async_sessionmaker(engine, expire_on_commit=False)

	# Verify connectivity before accepting requests. ``SELECT 1`` is a safe,
	# inexpensive query that does not modify any database data.
	async with engine.connect() as connection:
		await connection.execute(text("SELECT 1"))

	try:
		yield
	finally:
		# Dispose closes pooled database connections during application exit.
		await engine.dispose()
		engine = None
		session_factory = None


# FastAPI calls the lifespan manager automatically when the server starts and
# stops, giving the application one central place for resource management.
app = FastAPI(
	title="Legal DMS API",
	description="Asynchronous legal document management backend.",
	lifespan=lifespan,
)


@app.get("/")
async def root() -> dict[str, str]:
	"""Provide a simple health/status response for the root URL."""
	return {"status": "Legal DMS API is running"}
