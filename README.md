# Legal DMS

A standalone, local-first Legal Document Management System built for on-premise deployment. Designed to run entirely on local hardware with zero cloud dependencies, combining a native PySide6 desktop client, an asynchronous FastAPI backend, PostgreSQL metadata storage, and S3-compatible SeaweedFS object storage with Zstandard compression.

![Python](https://img.shields.io/badge/Python-3.11%2B-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-Async-009688)
![PySide6](https://img.shields.io/badge/UI-PySide6-41CD52)
![PostgreSQL](https://img.shields.io/badge/Database-PostgreSQL-336791)
![Docker](https://img.shields.io/badge/Infra-Docker%20Compose-2496ED)

---

## Architecture

```
+-----------------------------------+
|     PySide6 Desktop Client        |
|  - Split-Pane Docket & PDF Viewer |
|  - Metadata Upload Dialog         |
|  - Async QThread / HTTPX Client   |
+-----------------+-----------------+
                  | REST API (JWT Bearer Auth)
                  v
+-----------------------------------+
|         FastAPI Backend           |
|  - Auth & Role-Based Access       |
|  - Zstandard (.zst) Compression   |
|  - Chunked Stream Upload/Download |
+--------+-----------------+--------+
         |                 |
         v                 v
+-----------------+ +---------------+ +-----------+
|   PostgreSQL    | |   SeaweedFS   | |   Redis   |
| (SQLAlchemy 2.0)| |  (S3 API v4)  | |  (Cache)  |
+-----------------+ +---------------+ +-----------+
       All infrastructure containerized via Docker
```

---

## Key Features

- **Local-First & On-Premise:** Full stack runs locally via Docker Compose and a native desktop client—no external cloud hosting or recurring SaaS dependencies.
- **Zstandard Compression Pipeline:** Incoming PDFs and legal files are compressed on the fly with Zstandard (`.zst`) prior to object storage and decompressed seamlessly during streaming.
- **Split-Pane Native Desktop UI:** Browse the case docket on the left and view streamed PDFs directly in the integrated viewer on the right without leaving the application.
- **Case Metadata Ingestion:** Custom `UploadDialog` captures structured legal metadata (`Case Number`, `Client Name`) alongside document uploads and persists records to PostgreSQL.
- **JWT Authentication:** Token-based user registration and login (`/api/v1/register`, `/api/v1/login`) protecting all document endpoints.
- **Automated CI/CD:** GitHub Actions pipelines enforcing Ruff linting, Mypy static type checking, and Pytest verification across backend and desktop codebases.

---

## Tech Stack

| Layer | Technology |
| :--- | :--- |
| **Desktop Client** | Python, PySide6, HTTPX |
| **Backend API** | FastAPI, Uvicorn, Pydantic |
| **Database & ORM** | PostgreSQL, SQLAlchemy 2.0 (`asyncpg`) |
| **Object Storage** | SeaweedFS (S3-compatible via `aioboto3`, AWS SigV4) |
| **Compression** | Zstandard (`zstandard`) |
| **Cache / Broker** | Redis |
| **Infrastructure** | Docker, Docker Compose |
| **CI/CD & Quality** | GitHub Actions, Ruff, Mypy, Pytest |

---

## Project Structure

```
legal-dms/
├── backend/
│   ├── app/
│   │   ├── api/            # FastAPI route handlers (auth, documents)
│   │   ├── core/           # Config, security, JWT utilities
│   │   ├── models/         # SQLAlchemy 2.0 ORM models
│   │   ├── schemas/        # Pydantic request/response schemas
│   │   ├── services/       # Compression, SeaweedFS S3 streaming, PDF engine
│   │   └── main.py         # Application entrypoint
│   └── tests/              # Backend test suite
├── desktop/
│   ├── src/
│   │   ├── network/        # Thread-safe HTTPX ApiClient singleton
│   │   └── views/          # PySide6 UI views, UploadDialog, QThread workers
│   └── main.py             # Desktop application entrypoint
├── docker-compose.yml      # Local PostgreSQL, SeaweedFS, and Redis services
└── README.md
```

---

## Local Setup & Installation

### Prerequisites
- Python 3.11+
- Docker Desktop (with Docker Compose)
- Git

### 1. Clone the Repository
```
git clone [https://github.com/kumar-pavan-kb/legal-dms.git](https://github.com/kumar-pavan-kb/legal-dms.git)
cd legal-dms
```

### 2. Start Local Infrastructure
Spin up PostgreSQL, SeaweedFS, and Redis:
```
docker compose up -d
```

### 3. Configure Environment Variables
Create a `backend/.env` file matching your local Docker services:
```env
PROJECT_NAME="Legal DMS API"
VERSION="1.0.0"

# PostgreSQL
POSTGRES_USER=admin
POSTGRES_PASSWORD=securepassword123
POSTGRES_DB=legal_docs_db
DATABASE_URL=postgresql+asyncpg://admin:securepassword123@localhost:5432/legal_docs_db

# SeaweedFS (S3-Compatible Storage)
MINIO_ROOT_USER=admin
MINIO_ROOT_PASSWORD=admin_secret
MINIO_URL=localhost:8333
MINIO_BUCKET_NAME=legaldms

# Redis
REDIS_URL=redis://localhost:6379/0

# JWT Security (replace with `openssl rand -hex 32` for production)
SECRET_KEY=replace_with_a_secure_random_hex_key
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=480
```

### 4. Set Up Python Environment & Start the Backend
```
cd backend
python -m venv .venv

# Windows (PowerShell)
.\.venv\Scripts\Activate.ps1
# Linux / macOS
# source .venv/bin/activate

pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

### 5. Register an Admin Account
Open the interactive API documentation at `http://127.0.0.1:8000/docs` and execute `POST /api/v1/register` to create your initial user credentials.

### 6. Launch the Desktop Client
In a new terminal at the repository root (with the virtual environment activated):
```
python desktop/main.py
```

---

## Code Quality & CI

The repository runs automated checks on every push via GitHub Actions:
- **Linting:** `ruff check`
- **Static Typing:** `mypy backend/`
- **Testing:** `pytest`

---

## Roadmap

- [ ] Real-time local docket search and filtering via `QSortFilterProxyModel`
- [ ] Full document deletion pipeline (synchronized PostgreSQL + SeaweedFS purge)
- [ ] Coordinate-based PDF annotation and bookmarking
- [ ] Standalone executable packaging for turnkey client handover

---

## Author

**Pavan Kumar K B**  
GitHub: [@kumar-pavan-kb](https://github.com/kumar-pavan-kb)
