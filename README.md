# Legal DMS

A standalone, local-first Legal Document Management System built for on-premise deployment. Designed to run entirely on local hardware with zero cloud dependencies, combining a native PySide6 desktop client, an asynchronous FastAPI backend, PostgreSQL metadata storage, and S3-compatible SeaweedFS object storage with Zstandard compression.

![Python](https://img.shields.io/badge/Python-3.11%2B-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-Async-009688)
![PySide6](https://img.shields.io/badge/UI-PySide6-41CD52)
![PostgreSQL](https://img.shields.io/badge/Database-PostgreSQL-336791)
![Docker](https://img.shields.io/badge/Infra-Docker%20Compose-2496ED)

---

## Architecture

```text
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
- **Split-Pane Native Desktop UI:** Filter the case docket in real time across filenames, case numbers, and client names via `QSortFilterProxyModel`, and view streamed PDFs directly in the integrated `QtWebEngine` viewer.
- **Synchronized Deletion:** Deletes document records and binary objects atomically across PostgreSQL and SeaweedFS.
- **Case Metadata Ingestion:** Custom `UploadDialog` validates file selection and captures structured legal metadata (`Case Number`, `Client Name`) alongside document uploads.
- **Self-Healing Startup:** Automatically verifies PostgreSQL tables and creates the `legaldms` SeaweedFS S3 bucket during FastAPI startup, backed by `restart: unless-stopped` Docker services.
- **Turnkey Windows Operations:** Includes a PyInstaller `--onedir` executable build, a one-click `.bat` launcher (`start_legal_dms.bat`), and an automated PowerShell backup script (`scripts/backup_legal_dms.ps1`) with 14-day retention.
- **JWT Authentication:** Token-based user registration and login (`/api/v1/register`, `/api/v1/login`) protecting all document endpoints.
- **Automated CI/CD:** GitHub Actions pipelines enforcing Ruff linting, Mypy static type checking, and Pytest verification across backend and desktop codebases.

---

## Tech Stack

| Layer | Technology |
| :--- | :--- |
| **Desktop Client** | Python, PySide6 (`QtWebEngineWidgets`), HTTPX, PyInstaller |
| **Backend API** | FastAPI, Uvicorn, Pydantic |
| **Database & ORM** | PostgreSQL, SQLAlchemy 2.0 (`asyncpg`) |
| **Object Storage** | SeaweedFS (S3-compatible via `aioboto3`, AWS SigV4) |
| **Compression** | Zstandard (`zstandard`) |
| **Cache / Broker** | Redis |
| **Infrastructure** | Docker, Docker Compose |
| **CI/CD & Quality** | GitHub Actions, Ruff, Mypy, Pytest |

---

## Project Structure

```text
legal-dms/
├── backend/
│   ├── app/
│   │   ├── api/                # FastAPI route handlers (auth, documents)
│   │   ├── core/               # Config, security, JWT utilities
│   │   ├── models/             # SQLAlchemy 2.0 ORM models
│   │   ├── schemas/            # Pydantic request/response schemas
│   │   ├── services/           # Compression, SeaweedFS S3 streaming, PDF engine
│   │   └── main.py             # Application entrypoint & startup lifespan checks
│   ├── tests/                  # Backend test suite
│   └── requirements.txt
├── desktop/
│   ├── src/
│   │   ├── models/             # QAbstractTableModel formatting & proxy filtering
│   │   ├── network/            # Thread-safe HTTPX ApiClient singleton
│   │   ├── ui/                 # Main window layout & split-pane PDF viewer
│   │   └── views/              # LoginDialog, UploadDialog, QThread workers
│   ├── client.spec             # PyInstaller --onedir Windows build specification
│   ├── main.py                 # Desktop application entrypoint
│   └── requirements.txt
├── scripts/
│   └── backup_legal_dms.ps1    # Automated PostgreSQL & SeaweedFS backup script
├── docker-compose.yml          # PostgreSQL, SeaweedFS, and Redis services
├── start_legal_dms.bat         # One-click Windows startup launcher
└── README.md
```

---

## Local Setup & Installation

### Prerequisites
- Python 3.11+
- Docker Desktop (with Docker Compose)
- Git

### 1. Clone the Repository
```bash
git clone [https://github.com/kumar-pavan-kb/legal-dms.git](https://github.com/kumar-pavan-kb/legal-dms.git)
cd legal-dms
```

### 2. Start Local Infrastructure
Spin up PostgreSQL, SeaweedFS, and Redis:
```bash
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
```powershell
cd backend
python -m venv .venv

# Windows (PowerShell)
.\.venv\Scripts\Activate.ps1
# Linux / macOS
# source .venv/bin/activate

pip install -r requirements.txt
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### 5. Register an Admin Account
Open the interactive API documentation at `http://127.0.0.1:8000/docs` and execute `POST /api/v1/register` to create your initial user credentials.

### 6. Run or Package the Desktop Client
To run from source (in a new terminal at the repository root with the virtual environment activated):
```powershell
python desktop/main.py
```

To build the standalone Windows executable (`desktop\dist\LegalDMS\LegalDMS.exe`):
```powershell
cd desktop
pyinstaller --clean client.spec
```

---

## Windows Workstation Deployment (On-Site Handover)

1. **Install Prerequisites:** Install Docker Desktop on the Windows workstation and enable automatic startup on Windows login.
2. **Copy Application Bundle:** Place the `legal-dms` directory (including `docker-compose.yml`, `backend/`, `desktop/dist/LegalDMS/`, `start_legal_dms.bat`, and `scripts/`) at `C:\LegalDMS\`.
3. **Create Desktop Shortcut:** Right-click `C:\LegalDMS\start_legal_dms.bat` -> **Send to -> Desktop (create shortcut)** and rename it to **Legal DMS**.
4. **Configure Daily Backups:**
   - Open **Windows Task Scheduler** -> **Create Basic Task**.
   - Set a daily trigger (e.g., `6:00 PM`).
   - Choose **Start a program**, set **Program/script** to `powershell.exe`, and set **Add arguments** to:
     ```text
     -ExecutionPolicy Bypass -File "C:\LegalDMS\scripts\backup_legal_dms.ps1"
     ```
5. **Verify Installation:** Double-click the **Legal DMS** desktop shortcut, sign in, upload a sample PDF, confirm it opens in the right-hand viewer, and verify backups write to `C:\LegalDMS\backups\`.

---

## Code Quality & CI

The repository runs automated checks on every push via GitHub Actions:
- **Linting:** `ruff check` (backend & desktop)
- **Static Typing:** `mypy backend/` and `mypy desktop/src/`
- **Testing:** `pytest`

---

## Roadmap

- [x] Real-time local docket search and filtering via `QSortFilterProxyModel`
- [x] Full document deletion pipeline (synchronized PostgreSQL + SeaweedFS purge)
- [x] Standalone Windows executable packaging (`PyInstaller` `--onedir` build)
- [ ] Coordinate-based PDF annotation and bookmarking

---

## Author

**Pavan Kumar K B**  
GitHub: [@kumar-pavan-kb](https://github.com/kumar-pavan-kb)
