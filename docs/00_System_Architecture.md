System Architecture Specification: Legal-DMS
1. System Topology & Network Design
The system operates on a strict on-premise Client-Server model.

Backend Server (/backend): A dedicated local machine hosting backend services via Docker Compose (docker-compose.yml). No external internet exposure.

Desktop Client (/desktop): Windows/macOS desktop machines running the compiled PySide6 executable (client.spec).

Protocol: HTTP/REST for CRUD, WebSockets for real-time messaging, and QWebChannel for UI-to-JavaScript IPC.

2. Technology Stack & Directory Mapping
2.1 Backend (/backend)
Core API: FastAPI (Python 3.13+) routed in backend/app/api/v1/.

Database: PostgreSQL handled via SQLAlchemy (backend/app/models/) and Alembic for migrations (backend/alembic/).

Object Storage: MinIO. Managed via backend/app/services/minio_service.py. Provides localized blob storage for compressed files.

Task Queue & Workers: Redis + Celery. Located in backend/app/workers/. Handles CPU-intensive tasks (OCR, PDF normalization) asynchronously.

Normalization Engine: backend/app/services/pdf_engine.py wraps LibreOffice/Ghostscript headless conversions.

2.2 Desktop Client (/desktop)
GUI Framework: PySide6 (Qt for Python). Entry point at desktop/main.py.

Design Pattern: MVVM. Models (desktop/src/models/), Views (desktop/src/views/), and ViewModels (desktop/src/viewmodels/).

Document Viewer Engine: QWebEngineView embeds PDF.js (desktop/assets/web/pdfjs/viewer.html). This bridges desktop UI with absolute-coordinate PDF rendering.

Compression Buffer: Zstandard streaming implemented in desktop/workers/decompressor.py and file_uploader.py.

3. Core Database Entity-Relationship (ERD)
The SQLAlchemy schema (backend/app/models/) enforces strict Role-Based Access Control (RBAC):

User (user.py): id, department_id, role (Admin/Writer/Inspector), hashed_password, is_active.

Document (document.py): id, department_id, original_filename, status (Drafting, In Review, Approved, Rejected).

DocumentVersion (document.py): id, document_id, version_number, storage_path (MinIO URI), file_size_bytes, created_by.

Bookmark (bookmark.py): id, user_id, document_id, version_id (optional), page_number, custom_label. (Many-to-Many junction mapping).

Message (message.py): id, document_version_id, sender_id, content, timestamp.

Annotation (annotation.py): id, message_id, page_number, x0, y0, x1, y1, type (Highlight, Pen).

4. Sub-Systems & Architectural Data Flow
A. The Document Ingestion & Compression Pipeline
Designed to bypass standard FastAPI memory limits and reduce MinIO storage footprint:

Trigger: Writer selects file. desktop/workers/file_uploader.py starts a background QRunnable.

Streaming: The file is streamed via multipart POST /api/v1/documents/upload.

Normalization: If not a PDF, backend/app/workers/conversion_tasks.py runs Headless LibreOffice to normalize the document to a standard PDF format.

Compression: backend/app/services/compression.py buffers the PDF byte-stream through zstandard (zstd).

Storage: minio_service.py pipes the .zst byte-stream directly to the MinIO bucket using boto3 or minio Python client without blocking the event loop.

B. The Decompression & Viewing Pipeline
Request: Inspector clicks a document. Client calls GET /api/v1/documents/{id}/download.

Streaming: FastAPI yields the .zst byte-stream directly from MinIO using StreamingResponse.

In-Memory Decompression: desktop/workers/decompressor.py unzips the stream in RAM (no disk I/O) on a background thread.

Rendering: The byte array is injected into desktop/src/views/components/pdf_viewer.py via Base64/Blob URL into the embedded PDF.js instance.

C. The Coordinate-Anchored Annotation Engine
Selection Capture: Inspector highlights text in the PDF.js viewer. desktop/assets/web/qwebchannel.js grabs absolute coordinates [x0, y0, x1, y1] and pageNumber.

IPC Bridge: Coordinates pass from JavaScript to Python via PySide6.QtWebChannel.

Persistence & Broadcast: desktop/network/ws_client.py sends the payload to FastAPI (backend/app/api/v1/websockets/chat.py). FastAPI saves to Postgres and echoes it to connected clients.

Target Rerender: The Writer's client receives the socket event, passes coordinates to their pdf_viewer.py, triggering PDF.js to paint the annotation overlay.

D. The Bookmarking Engine
Global Bookmarks: Handled via backend/app/api/v1/bookmarks.py. The Writer stars a document, which updates desktop/src/views/components/bookmark_panel.py.

Internal PDF Bookmarks: Right-clicking inside pdf_viewer.py triggers an event capturing pageNumber. When this bookmark is selected later, the frontend injects a command via QWebChannel to pdfViewer.currentPageNumber, jumping the viewer to the exact page instantly.