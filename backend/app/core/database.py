from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.config import database_url_for_asyncpg

# Create the asynchronous engine and a factory for request-level sessions
engine = create_async_engine(database_url_for_asyncpg(), pool_pre_ping=True)
session_factory = async_sessionmaker(engine, expire_on_commit=False)


async def get_db():
    async with session_factory() as session:
        yield session
