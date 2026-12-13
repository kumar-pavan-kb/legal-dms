# Legal DMS

A local-first Document Management System built with an asynchronous FastAPI backend, Zstandard-compressed S3 object storage, PostgreSQL metadata persistence, and a native PySide6 desktop client. Engineered for low-latency PDF streaming, real-time docket search, and deterministic local deployment without external cloud dependencies.

![Python](https://img.shields.io/badge/Python-3.11%2B-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-Async-009688)
![PySide6](https://img.shields.io/badge/UI-PySide6-41CD52)
![PostgreSQL](https://img.shields.io/badge/Database-PostgreSQL-336791)
![Docker](https://img.shields.io/badge/Infra-Docker%20Compose-2496ED)

---

## Preview

> *Add 2–3 screenshots here (Login Screen, Split-Pane Docket & Embedded PDF Viewer, Metadata Upload Dialog) via GitHub's web editor by dragging and dropping PNGs.*

---

## Architecture

```text
+-----------------------------------+
|     PySide6 Desktop Client        |
|  - Split-Pane Docket & PDF Viewer |
|  - QSortFilterProxyModel Search   |
|  - Async QThread / HTTPX Workers  |
+-----------------+-----------------+
                  | REST API (JWT Bearer Auth)
                  v
+-----------------------------------+
|         FastAPI Backend           |
|  - Async SQLAlchemy 2.0 + Alembic |
|  - Zstandard (.zst) Compression   |
|  - Chunked Stream Upload/Download |
+--------+-----------------+--------+
         |                 |
         v                 v
+-----------------+ +---------------+ +-----------+
|   PostgreSQL    | |   SeaweedFS   | |   Redis   |
|   (Metadata)    | |  (S3 API v4)  | |  (Cache)  |
+-----------------+ +---------------+ +-----------+
       All infrastructure containerized via Docker
```

---

## Engineering Highlights

- **Streaming Compression Pipeline:** Compresses incoming PDFs on the fly with `zstandard` before streaming objects to SeaweedFS via `aioboto3` (AWS SigV4), reducing storage footprint while decompressing transparently on download.
- **Synchronized Dual-Store Consistency:** Coordinates metadata rows in PostgreSQL (`asyncpg` + SQLAlchemy 2.0) with binary objects in SeaweedFS across upload, retrieval, and atomic deletion workflows.
- **Non-Blocking Desktop Concurrency:** Offloads all network I/O and file transfers to `QThread` workers backed by a thread-safe `httpx` client singleton, keeping the PySide6 UI responsive during large PDF streams.
- **Instant Client-Side Filtering:** Uses a custom `QAbstractTableModel` paired with `QSortFilterProxyModel` for zero-latency filtering across filenames, case numbers, and client names.
- **Self-Healing Startup & Packaging:** Verifies database schemas and provisions the S3 bucket automatically during FastAPI's `lifespan` hook, with a PyInstaller `--onedir` build bundling `QtWebEngine` into a standalone Windows executable.
- **Automated CI/CD:** Runs dual GitHub Actions pipelines enforcing `ruff` linting, strict `mypy` static type checking, and `pytest` suites across both backend and desktop packages.

---

## Tech Stack

| Layer | Technology |
| :--- | :--- |
| **Backend API** | Python 3.11+, FastAPI, Uvicorn, Pydantic, JWT (`HS256`) |
| **Database & ORM** | PostgreSQL 16, SQLAlchemy 2.0 (Async), `asyncpg`, Alembic |
| **Object Storage** | SeaweedFS (S3-compatible API via `aioboto3`) |
| **Compression & Cache** | Zstandard (`zstandard`), Redis 7 |
| **Desktop Client** | PySide6 (`QtWebEngineWidgets`), `httpx`, PyInstaller |
| **Infra & CI/CD** | Docker, Docker Compose, GitHub Actions, Ruff, Mypy, Pytest |

---

## Project Structure

```text
legal-dms/
├── backend/
│   ├── app/
│   │   ├── api/                # Versioned REST endpoints (auth, documents)
│   │   ├── core/               # Configuration, async DB engine, JWT security
│   │   ├── models/             # SQLAlchemy 2.0 ORM models
│   │   ├── schemas/            # Pydantic request/response contracts
│   │   ├── services/           # Zstandard compression, SeaweedFS S3 streaming
│   │   └── main.py             # FastAPI app entrypoint & lifespan hooks
│   ├── tests/                  # Backend integration & unit tests
│   └── requirements.txt
├── desktop/
│   ├── src/
│   │   ├── models/             # QAbstractTableModel & proxy filter logic
│   │   ├── network/            # Thread-safe HTTPX ApiClient singleton
│   │   ├── ui/                 # Split-pane main window & QtWebEngine PDF viewer
│   │   └── views/              # LoginDialog, UploadDialog, QThread workers
│   ├── client.spec             # PyInstaller --onedir Windows build spec
│   ├── main.py                 # Desktop client entrypoint
│   └── requirements.txt
├── scripts/
│   └── backup_legal_dms.ps1    # Automated PostgreSQL & SeaweedFS snapshot script
├── docker-compose.yml          # PostgreSQL, SeaweedFS, and Redis services
├── start_legal_dms.bat         # One-click Windows stack launcher
└── README.md
```

---

## Quickstart

### 1. Clone & Start Infrastructure
```bash
git clone [https://github.com/kumar-pavan-kb/legal-dms.git](https://github.com/kumar-pavan-kb/legal-dms.git)
cd legal-dms
docker compose up -d
```

### 2. Configure Backend Environment
Create `backend/.env`:
```env
PROJECT_NAME="Legal DMS API"
VERSION="1.0.0"

POSTGRES_USER=admin
POSTGRES_PASSWORD=securepassword123
POSTGRES_DB=legal_docs_db
DATABASE_URL=postgresql+asyncpg://admin:securepassword123@localhost:5432/legal_docs_db

MINIO_ROOT_USER=admin
MINIO_ROOT_PASSWORD=admin_secret
MINIO_URL=localhost:8333
MINIO_BUCKET_NAME=legaldms

REDIS_URL=redis://localhost:6379/0

SECRET_KEY=replace_with_a_secure_random_hex_key
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=480
```

### 3. Run the FastAPI Backend
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```
Register an initial user via `POST /api/v1/register` in the interactive Swagger UI at `http://127.0.0.1:8000/docs`.

### 4. Run or Build the Desktop Client
```powershell
# Run from source
python desktop/main.py

# Or package standalone Windows executable (desktop/dist/LegalDMS/LegalDMS.exe)
cd desktop
pyinstaller --clean client.spec
```

---

## Author

**Pavan Kumar K B**  
GitHub: [@kumar-pavan-kb](https://github.com/kumar-pavan-kb)
