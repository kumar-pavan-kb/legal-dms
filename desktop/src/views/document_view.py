from typing import Any

from PySide6.QtCore import QModelIndex, QThread, QUrl, Signal
from PySide6.QtWebEngineCore import QWebEngineSettings
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import (
    QFileDialog,
    QMessageBox,
    QPushButton,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from ..models.document_table_model import DocumentTableModel
from ..network.api_client import ApiClient
from ..viewmodels.document_worker import DocumentFetcherThread


class DocumentUploaderThread(QThread):
    success_signal = Signal()
    error_signal = Signal(str)

    def __init__(
        self, client: ApiClient, file_path: str, parent: QWidget | None = None
    ) -> None:
        super().__init__(parent)
        self._client = client
        self.file_path = file_path

    def run(self) -> None:
        try:
            response = self._client.upload_document(self.file_path)
            response.raise_for_status()
            self.success_signal.emit()
        except Exception as error:
            self.error_signal.emit(str(error))


class DocumentViewerWindow(QWidget):
    def __init__(self, document_id: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"Legal DMS - Document Viewer (ID: {document_id})")
        self.resize(1024, 768)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self.web_view = QWebEngineView()
        # Hit the new FastAPI streaming endpoint directly
        url = QUrl(f"http://127.0.0.1:8000/api/v1/documents/{document_id}/stream")
        self.web_view.setUrl(url)

        layout.addWidget(self.web_view)


class DocumentView(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)

        self.api_client = ApiClient()
        self.document_fetcher = DocumentFetcherThread(self.api_client)

        self.upload_button = QPushButton("Upload Document")
        self.fetch_button = QPushButton("Fetch Documents")
        self.table_view = QTableView()

        layout = QVBoxLayout(self)
        layout.addWidget(self.upload_button)
        layout.addWidget(self.fetch_button)
        layout.addWidget(self.table_view)

        self.fetch_button.clicked.connect(self.document_fetcher.start)
        self.document_fetcher.success_signal.connect(self.on_documents_fetched)
        self.upload_button.clicked.connect(self._select_and_upload_file)

        # Wire up the double-click event to the table
        self.table_view.doubleClicked.connect(self._on_row_double_clicked)

        # Keep a reference to the viewer window so it doesn't get garbage collected
        self.viewer_window = None

    def _select_and_upload_file(self) -> None:
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Legal Document",
            "",
            "PDF Files (*.pdf);;Text Files (*.txt);;All Files (*)",
        )
        if file_path:
            self.upload_button.setEnabled(False)
            self.upload_button.setText("Uploading to SeaweedFS...")

            self.uploader = DocumentUploaderThread(self.api_client, file_path, self)
            self.uploader.success_signal.connect(self._on_upload_success)
            self.uploader.error_signal.connect(self._on_upload_error)
            self.uploader.start()

    def _on_upload_success(self) -> None:
        self.upload_button.setEnabled(True)
        self.upload_button.setText("Upload Document")
        self.document_fetcher.start()

    def _on_upload_error(self, error: str) -> None:
        self.upload_button.setEnabled(True)
        self.upload_button.setText("Upload Document")
        QMessageBox.critical(
            self, "Upload Failed", f"Could not upload document:\n{error}"
        )

    def on_documents_fetched(self, data: list[dict[str, Any]]) -> None:
        model = DocumentTableModel(data)
        self.table_view.setModel(model)

    def _on_row_double_clicked(self, index: QModelIndex) -> None:
        # Extract the document ID from the 4th column (index 3) of the clicked row
        id_index = index.siblingAtColumn(3)
        document_id = id_index.data()

        if document_id:
            self.viewer_window = DocumentViewerWindow(str(document_id))
            self.viewer_window.show()


class DocumentViewerWindow(QWidget):
    def __init__(self, document_id: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"Legal DMS - Document Viewer (ID: {document_id})")
        self.resize(1024, 768)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self.web_view = QWebEngineView()

        # Explicitly enable the native Chromium PDF Viewer
        self.web_view.settings().setAttribute(
            QWebEngineSettings.WebAttribute.PdfViewerEnabled, True
        )
        self.web_view.settings().setAttribute(
            QWebEngineSettings.WebAttribute.PluginsEnabled, True
        )

        # Hit the FastAPI streaming endpoint
        url = QUrl(f"http://127.0.0.1:8000/api/v1/documents/{document_id}/stream")
        self.web_view.setUrl(url)

        layout.addWidget(self.web_view)
