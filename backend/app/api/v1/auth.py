from datetime import datetime, timedelta, timezone
from typing import Annotated, Any

import jwt
from app.core.config import settings
from app.core.database import get_db
from app.core.security import verify_password
from app.models.user import User
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter()


class LoginRequest(BaseModel):
    username: str
    password: str


@router.post("/login")
async def login(
    credentials: LoginRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    result = await db.execute(select(User).where(User.username == credentials.username))
    user = result.scalar_one_or_none()
    if user is None or not verify_password(credentials.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid username or password")

    # 2. Generate JWT Token
    expire = datetime.now(timezone.utc) + timedelta(
        minutes=settings.access_token_expire_minutes
    )
    to_encode: dict[str, Any] = {"sub": user.username, "exp": expire}
    token = jwt.encode(to_encode, settings.secret_key, algorithm=settings.algorithm)

    return {"access_token": token, "token_type": "bearer", "user": user.username}


from passlib.context import CryptContext
from pydantic import BaseModel
from sqlalchemy.exc import IntegrityError

# Set up the bcrypt hasher (if you don't already have this imported from a security utility file)
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


# 1. Define the expected JSON payload for registration
class UserCreate(BaseModel):
    username: str
    password: str
    # You can add email, role, or department fields here later!


# 2. Create the registration endpoint
@router.post("/register", status_code=201)
async def register_user(
    user_in: UserCreate, db: Annotated[AsyncSession, Depends(get_db)]
):
    """Register a new secure user into the system."""
    # Hash the raw password
    hashed_pw = pwd_context.hash(user_in.password)

    # Create the user model instance
    new_user = User(username=user_in.username, hashed_password=hashed_pw)
    db.add(new_user)

    try:
        # Attempt to save to PostgreSQL
        await db.commit()
        return {"message": "User created successfully", "username": new_user.username}
    except IntegrityError:
        # If the username already exists, undo the transaction and return a clean error
        await db.rollback()
        raise HTTPException(
            status_code=400,
            detail=f"The username '{user_in.username}' is already taken.",
        )
