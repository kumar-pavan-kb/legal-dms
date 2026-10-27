import asyncio

from sqlalchemy.ext.asyncio import async_sessionmaker

from app.core.database import engine
from app.core.security import password_context
from app.models.user import User


async def seed_user() -> None:
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    try:
        async with session_factory() as session:
            user = User(
                username="admin",
                hashed_password=password_context.hash("securepassword123"),
            )
            session.add(user)
            await session.commit()
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(seed_user())
