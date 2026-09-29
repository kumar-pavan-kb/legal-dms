from datetime import datetime, timedelta, timezone

import jwt
from app.core.config import settings
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

router = APIRouter()


class LoginRequest(BaseModel):
    username: str
    password: str


@router.post("/login")
async def login(credentials: LoginRequest):
    # 1. ULTIMATE BYPASS: Direct string matching, no bcrypt
    if credentials.username != "pavan" or credentials.password != "password":
        raise HTTPException(status_code=401, detail="Invalid username or password")

    # 2. Generate JWT Token
    expire = datetime.now(timezone.utc) + timedelta(
        minutes=settings.access_token_expire_minutes
    )
    to_encode = {"sub": credentials.username, "exp": expire}
    token = jwt.encode(to_encode, settings.secret_key, algorithm=settings.algorithm)

    return {"access_token": token, "token_type": "bearer", "user": credentials.username}
