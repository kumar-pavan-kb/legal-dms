from pathlib import Path

import httpx
import zstandard
from PySide6.QtCore import QObject, QRunnable, QThreadPool, Signal, Slot

from ..network.api_client import ApiClient, api_client


class _UploadWorkerSignals(QObject):
    succeeded = Signal(str)
    failed = Signal(str)
    finished = Signal(object)


class _UploadWorker(QRunnable):
    def __init__(self, client: ApiClient, file_path: str) -> None:
        super().__init__()
        self.client = client
        self.file_path = file_path
        self.signals = _UploadWorkerSignals()

    @Slot()
    def run(self) -> None:
        filename = Path(self.file_path).name
        try:
            with open(self.file_path, "rb") as document_file:
                original_bytes = document_file.read()

            compressed_bytes = zstandard.ZstdCompressor().compress(original_bytes)
            response = self.client.post(
                "http://localhost:8000/api/v1/documents/upload",
                files={
                    "file": (
                        filename,
                        compressed_bytes,
                        "application/octet-stream",
                    )
                },
            )
            response.raise_for_status()
            self.signals.succeeded.emit(filename)
        except httpx.HTTPStatusError as error:
            self.signals.failed.emit(self._response_error(error.response))
        except httpx.RequestError:
            self.signals.failed.emit(
                "Unable to connect to the server. Check your connection and try again."
            )
        except (OSError, zstandard.ZstdError) as error:
            self.signals.failed.emit(f"Unable to prepare the document: {error}")
        finally:
            self.signals.finished.emit(self)

    @staticmethod
    def _response_error(response: httpx.Response) -> str:
        try:
            body = response.json()
        except ValueError:
            body = None

        if isinstance(body, dict):
            detail = body.get("detail") or body.get("message")
            if detail:
                return str(detail)
        return f"Upload failed (HTTP {response.status_code})."


class MainViewModel(QObject):
    upload_succeeded = Signal(str)
    upload_failed = Signal(str)

    def __init__(
        self,
        client: ApiClient | None = None,
        parent: QObject | None = None,
    ) -> None:
        super().__init__(parent)
        self._client = client or api_client
        self._workers: set[_UploadWorker] = set()
        self.welcome_message = "Welcome to Legal DMS"

    @Slot(str)
    def upload_document(self, file_path: str) -> None:
        worker = _UploadWorker(self._client, file_path)
        worker.signals.succeeded.connect(self.upload_succeeded)
        worker.signals.failed.connect(self.upload_failed)
        worker.signals.finished.connect(self._forget_worker)
        self._workers.add(worker)
        QThreadPool.globalInstance().start(worker)

    @Slot(object)
    def _forget_worker(self, worker: _UploadWorker) -> None:
        self._workers.discard(worker)
