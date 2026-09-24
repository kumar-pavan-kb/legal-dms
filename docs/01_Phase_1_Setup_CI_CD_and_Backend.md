Phase 1: Environment Setup, CI/CD, & Backend Foundation (incl. Bookmarking)
Objective
Establish a professional, Git-tracked VS Code workspace fully integrated with GitHub Copilot. Set up automated GitHub Actions CI/CD. Deploy the local Docker infrastructure and implement the core FastAPI backend, including Role-Based Access Control (RBAC) and the Deep Bookmarking System.

1. VS Code & GitHub Copilot Workspace Setup
Before writing code, configure your IDE to enforce strict formatting and provide GitHub Copilot with the exact context of your architecture.

Action: Create a .vscode/ folder at the root of your project and add these files:

.vscode/extensions.json (Forces standard extensions for the team)

JSON
{
  "recommendations": [
    "ms-python.python",
    "ms-python.vscode-pylance",
    "charliermarsh.ruff",
    "github.copilot",
    "github.copilot-chat",
    "mtxr.sqltools",
    "ms-azuretools.vscode-docker"
  ]
}
.vscode/settings.json (Forces strict linting and formatting)

JSON
{
  "python.formatting.provider": "none",
  "editor.formatOnSave": true,
  "editor.codeActionsOnSave": {
    "source.fixAll.ruff": "explicit",
    "source.organizeImports.ruff": "explicit"
  },
  "python.analysis.typeCheckingMode": "strict"
}
.github/copilot-instructions.md (Critical: This tells Copilot how to write code for your specific stack).

Markdown
# General Architecture Rules
- Backend: FastAPI, Python 3.13+, SQLAlchemy 2.0 (asyncpg), Pydantic V2.
- Frontend: PySide6, QWebEngineView for PDF.js integration.
- Strictly adhere to Clean Architecture principles (separate Routers, Services, Repositories).
- Never use synchronous database calls; always use async SQLAlchemy sessions.
- Do not invent mock data unless explicitly asked. Use proper PostgreSQL types (e.g., UUIDs).
- All API endpoints must be documented using FastAPI's standard OpenAPI parameters.
2. Git Version Control & GitHub Actions CI/CD
Action: Initialize Git (git init). Create a .gitignore specifically for Python, PySide6 (*.pyc, __pycache__), and environment variables (.env).

Action: Set up the CI/CD pipeline to ensure no broken code is ever merged. Create .github/workflows/ci.yml:

YAML
name: Backend CI/CD Pipeline

on:
  push:
    branches: [ "main", "develop" ]
  pull_request:
    branches: [ "main", "develop" ]

jobs:
  test-and-lint:
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v4
    
    - name: Set up Python 3.13
      uses: actions/setup-python@v5
      with:
        python-version: "3.13"
        cache: "pip"
        
    - name: Install dependencies
      run: |
        python -m pip install --upgrade pip
        pip install ruff mypy pytest httpx
        pip install -r backend/requirements.txt
        
    - name: Lint with Ruff
      run: ruff check backend/
      
    - name: Static Type Checking with Mypy
      run: mypy backend/
      
    - name: Run Pytest
      run: pytest backend/tests/
3. Local Infrastructure (Docker Compose)
Action: Create docker-compose.yml in the root folder to spin up the local server environment.

YAML
version: '3.8'
services:
  postgres:
    image: postgres:16-alpine
    environment:
      POSTGRES_USER: admin
      POSTGRES_PASSWORD: securepassword123
      POSTGRES_DB: legal_docs_db
    ports: ["5432:5432"]
    volumes: ["pgdata:/var/lib/postgresql/data"]
    restart: unless-stopped

  redis:
    image: redis:7-alpine
    ports: ["6379:6379"]
    restart: unless-stopped

  minio:
    image: minio/minio:latest
    environment:
      MINIO_ROOT_USER: admin
      MINIO_ROOT_PASSWORD: securepassword123
    command: server /data --console-address ":9001"
    ports: ["9000:9000", "9001:9001"]
    volumes: ["miniodata:/data"]
    restart: unless-stopped

volumes:
  pgdata:
  miniodata:
4. The Bookmarking System & Database Schema
Bookmarking is a core feature. It must support Document-Level Bookmarks (saving a full case for quick access) and Deep Bookmarks (saving a specific page/paragraph within a 500-page document with notes).

Action: In backend/app/models/, use SQLAlchemy 2.0 to define the following entities:

Department & User: Standard RBAC hierarchy.

Document & DocumentVersion: Core file storage references (linked to MinIO).

BookmarkFolder: id, user_id (FK), name, color_code. (Allows users to organize bookmarks into folders like "Precedents" or "Pending Review").

Bookmark:

id (UUID, Primary Key)

user_id (UUID, Foreign Key) -> The user who created the bookmark.

folder_id (UUID, Foreign Key, Nullable) -> Organization folder.

document_id (UUID, Foreign Key) -> The document being bookmarked.

page_number (Integer, Nullable) -> Used for Deep Bookmarking.

title (String) -> E.g., "Crucial Dissenting Opinion".

notes (Text, Nullable) -> Inspector/Writer's private notes on this bookmark.

created_at (DateTime)

5. FastAPI Endpoints & JWT Authentication
Action: Implement the authentication flow in app/api/v1/auth.py (JWT generation) and standard CRUD routes.

Specifically, create app/api/v1/bookmarks.py with these endpoints:

POST /bookmarks/ -> Creates a deep bookmark (requires document ID and page number).

GET /bookmarks/ -> Returns the user's bookmarks, organized by folder_id.

GET /bookmarks/{document_id} -> Retrieves all deep bookmarks for a specific document so PySide6 can render them dynamically in the sidebar.

AI Copilot Prompts for Execution
When you open a new chat in VS Code's GitHub Copilot, use these exact prompts. The AI will automatically read your .github/copilot-instructions.md.

Prompt 1 (Database setup): "Set up the SQLAlchemy 2.0 async engine and Base declarative class in backend/app/core/database.py. Then write the models for User, Department, Document, BookmarkFolder, and Bookmark as defined in my architecture."

Prompt 2 (Bookmarking API): "Write the FastAPI router and Pydantic schemas for the Bookmarking system in backend/app/api/v1/bookmarks.py. Include endpoints to create a bookmark, fetch all folders for the current user, and fetch all bookmarks for a specific document. Use async SQLAlchemy sessions."

Prompt 3 (Authentication): "Write the JWT login endpoint in backend/app/api/v1/auth.py. Ensure the JWT payload contains the user_id, role, and department_id. Create a dependency get_current_user to secure the bookmarking endpoints."








NEW PHASE 1:

# Phase 1: Environment Setup, CI/CD, & Backend Foundation

## Objective
Establish a professional, Git-tracked VS Code workspace fully integrated with GitHub Copilot. Set up automated GitHub Actions CI/CD for Python 3.14. Deploy the local Docker infrastructure and implement the core FastAPI backend, including Role-Based Access Control (RBAC) and the deep Bookmarking System.

## 1. VS Code & GitHub Copilot Workspace Setup
These configurations enforce strict formatting and provide GitHub Copilot with the exact context of the architecture.

**`.vscode/extensions.json`**
```json
{
  "recommendations": [
    "ms-python.python",
    "ms-python.vscode-pylance",
    "charliermarsh.ruff",
    "github.copilot",
    "github.copilot-chat",
    "ms-azuretools.vscode-docker"
  ]
}