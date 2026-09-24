# General Architecture Rules
- Backend: FastAPI, Python 3.14+, SQLAlchemy 2.0 (asyncpg), Pydantic V2.
- Frontend: PySide6, QWebEngineView for PDF.js integration.
- Strictly adhere to Clean Architecture principles (separate Routers, Services, Repositories).
- Never use synchronous database calls; always use async SQLAlchemy sessions.
- Do not invent mock data unless explicitly asked. Use proper PostgreSQL types (e.g., UUIDs).
- All API endpoints must be documented using FastAPI's standard OpenAPI parameters.