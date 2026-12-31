# Legal DMS

![IBM LinuxONE s390x CI](https://github.com/kumar-pavan-kb/legal-dms/actions/workflows/s390x-ci.yml/badge.svg)


A local-first Document Management System built with an asynchronous FastAPI backend, Zstandard-compressed S3 object storage, PostgreSQL metadata persistence, and a native PySide6 desktop client. Engineered for low-latency PDF streaming, real-time docket search, and deterministic local deployment without external cloud dependencies.

![Python](https://img.shields.io/badge/Python-3.11%2B-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-Async-009688)
![PySide6](https://img.shields.io/badge/UI-PySide6-41CD52)
![PostgreSQL](https://img.shields.io/badge/Database-PostgreSQL-336791)
![Docker](https://img.shields.io/badge/Infra-Docker%20Compose-2496ED)

---
## Preview

<img width="1882" height="597" alt="Legal DMS Split-Pane Workspace" src="https://github.com/user-attachments/assets/3b16d7d9-300b-4f4b-84f4-f6131f68670f" />


---

## Architecture

```mermaid
flowchart TB
    subgraph Client ["Desktop Client Layer — PySide6 (Qt6) / PyInstaller Binary"]
        direction LR
        UI["<b>Split-Pane Workspace</b><br/>QTableView · QSortFilterProxyModel<br/>UploadDialog (Case & Client Metadata)"]
        Viewer(["<b>Embedded PDF Viewer</b><br/>QWebEngineView (Chromium)<br/>Zero-Disk Inline Rendering"])
        Workers["<b>Background QThreads</b><br/>Fetcher · Uploader · Deleter<br/>Non-Blocking Signals & Slots"]
        HttpClient["<b>ApiClient (httpx)</b><br/>Thread-Safe REST Client<br/>JWT Bearer Auth"]

        UI <-->|"Qt Signals / Slots"| Workers
        Workers --> HttpClient
    end

    subgraph Backend ["Backend API Layer — Async FastAPI (Uvicorn ASGI)"]
        direction TB
        subgraph Routers ["REST API Routers (/api/v1)"]
            direction LR
            Auth["<b>Auth Router</b><br/>POST /auth/login<br/>JWT + bcrypt"]
            Docs["<b>Documents Router</b><br/>POST /upload · GET /<br/>GET /{id}/stream · DELETE /{id}"]
        end

        subgraph Engine ["Core Async Services & Streaming Pipeline"]
            direction LR
            Zstd["<b>Zstandard Stream Engine</b><br/>Upload: ZstdCompressor(level=3)<br/>Stream: ZstdDecompressor + flush()<br/>~64 KB Constant RAM / Stream"]
            S3["<b>Object Storage Service</b><br/>aioboto3 Async S3v4 Client<br/>iter_chunked(65536)<br/>Startup Bucket Self-Healing"]
            ORM["<b>Async Data Layer</b><br/>SQLAlchemy 2.0 AsyncSession<br/>asyncpg Connection Pool"]
        end

        Auth --> ORM
        Docs -->|"Metadata CRUD"| ORM
        Docs <==>|"64 KB Chunked Pipeline"| Zstd
        Zstd <==>|"Compressed .zst Stream"| S3
    end

    subgraph Infra ["Local Infrastructure Layer — Docker Compose"]
        direction LR
        PG[("<b>PostgreSQL 16</b><br/>documents · users<br/>ACID Metadata & Indexes")]
        SW[("<b>SeaweedFS (S3 :8333)</b><br/>Bucket: legaldms<br/>UUID-Keyed .zst Blobs")]
        RD[("<b>Redis 7 (:6379)</b><br/>In-Memory Cache<br/>Session & Token State")]
    end

    HttpClient -->|"JSON + JWT"| Auth
    HttpClient <-->|"REST Metadata"| Docs
    Docs ==>|"StreamingResponse (application/pdf)"| Viewer
    ORM <-->|"Async TCP (:5432)"| PG
    S3 <==>|"Async S3 Put / Get / Delete"| SW
    Docs -.->|"State / Cache"| RD

    style Client fill:none,stroke:#38bdf8,stroke-width:1.5px,stroke-dasharray:5 5
    style Backend fill:none,stroke:#2dd4bf,stroke-width:1.5px,stroke-dasharray:5 5
    style Routers fill:none,stroke:#64748b,stroke-width:1px,stroke-dasharray:3 3
    style Engine fill:none,stroke:#818cf8,stroke-width:1px,stroke-dasharray:3 3
    style Infra fill:none,stroke:#fb7185,stroke-width:1.5px,stroke-dasharray:5 5

    classDef clientNode fill:#0f172a,stroke:#38bdf8,stroke-width:2px,color:#f8fafc
    classDef apiNode fill:#042f2e,stroke:#2dd4bf,stroke-width:2px,color:#f0fdfa
    classDef hotPathNode fill:#1e1b4b,stroke:#818cf8,stroke-width:2.5px,color:#eef2ff
    classDef infraNode fill:#271219,stroke:#fb7185,stroke-width:2px,color:#fff1f2

    class UI,Viewer,Workers,HttpClient clientNode
    class Auth,Docs,ORM apiNode
    class Zstd,S3 hotPathNode
    class PG,SW,RD infraNode
```

<details>
<summary><b>View Request Lifecycle: Ingestion & Zero-Disk Streaming Sequence</b></summary>

```mermaid
sequenceDiagram
    autonumber
    actor Advocate
    participant Qt as PySide6 Client
    participant API as FastAPI Backend
    participant Zstd as Zstandard Engine
    participant S3 as SeaweedFS (S3)
    participant DB as PostgreSQL

    rect rgba(56, 189, 248, 0.08)
        Note over Advocate,DB: 1. Document Ingestion Pipeline
        Advocate->>Qt: Select PDF + Case/Client Metadata
        Qt->>API: POST /api/v1/documents/upload (QThread + Multipart)
        API->>Zstd: Compress payload (level=3)
        Zstd-->>API: Compressed .zst stream
        API->>S3: upload_fileobj(Bucket="legaldms", Key=UUID)
        S3-->>API: 200 OK
        API->>DB: INSERT Document metadata (is_compressed=True)
        DB-->>API: Committed Row
        API-->>Qt: 200 DocumentResponse (JSON)
    end

    rect rgba(129, 140, 248, 0.10)
        Note over Advocate,DB: 2. Constant-Memory Streaming Viewer Pipeline
        Advocate->>Qt: Double-click docket row
        Qt->>API: QWebEngineView GET /api/v1/documents/{id}/stream
        API->>DB: SELECT seaweedfs_file_id, filename, is_compressed
        DB-->>API: Metadata Record
        API->>S3: get_object(Key=seaweedfs_file_id)
        loop Every 64 KB Chunk (iter_chunked)
            S3-->>API: Compressed .zst chunk
            API->>Zstd: decompressor.decompress(chunk)
            Zstd-->>API: Raw PDF bytes
            API-->>Qt: StreamingResponse chunk (application/pdf)
        end
        API->>Zstd: decompressor.flush()
        Zstd-->>API: Final tail bytes
        API-->>Qt: Complete stream -> Inline PDF render
    end
```

</details>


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
