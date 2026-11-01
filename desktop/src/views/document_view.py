from typing import Any

from PySide6.QtCore import QModelIndex, Qt, QThread, QUrl, Signal
from PySide6.QtWebEngineCore import QWebEngineSettings
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSplitter,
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
        self,
        client: ApiClient,
        file_path: str,
        case_number: str,
        client_name: str,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._client = client
        self.file_path = file_path
        self.case_number = case_number
        self.client_name = client_name

    def run(self) -> None:
        try:
            response = self._client.upload_document(
                self.file_path, self.case_number, self.client_name
            )
            response.raise_for_status()
            self.success_signal.emit()
        except Exception as error:  # noqa: BLE001
            self.error_signal.emit(str(error))


class UploadDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Upload Legal Document")
        self.resize(400, 150)
        self.file_path = ""

        layout = QFormLayout(self)

        # File selection row
        self.file_btn = QPushButton("Browse...")
        self.file_label = QLabel("No file selected")
        file_layout = QHBoxLayout()
        file_layout.addWidget(self.file_btn)
        file_layout.addWidget(self.file_label)
        layout.addRow("Document:", file_layout)

        # Metadata rows
        self.case_number_input = QLineEdit()
        self.case_number_input.setPlaceholderText("e.g., CV-2026-104")
        layout.addRow("Case Number:", self.case_number_input)

        self.client_name_input = QLineEdit()
        self.client_name_input.setPlaceholderText("e.g., Wayne Enterprises")
        layout.addRow("Client Name:", self.client_name_input)

        # Dialog buttons (OK/Cancel)
        self.buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        layout.addWidget(self.buttons)

        self.file_btn.clicked.connect(self.browse_file)
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)

    def browse_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Select PDF", "", "PDF Files (*.pdf);;All Files (*)"
        )
        if path:
            self.file_path = path
            self.file_label.setText(path.split("/")[-1])


class DocumentView(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)

        self.api_client = ApiClient()
        self.document_fetcher = DocumentFetcherThread(self.api_client)

        # Main Splitter Layout
        self.main_layout = QVBoxLayout(self)
        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        self.main_layout.addWidget(self.splitter)

        # --- Left Pane: Controls & Table ---
        self.left_pane = QWidget()
        self.left_layout = QVBoxLayout(self.left_pane)
        self.left_layout.setContentsMargins(0, 0, 0, 0)

        self.upload_button = QPushButton("Upload Legal Document")
        self.fetch_button = QPushButton("Refresh Docket")
        self.table_view = QTableView()

        # Apply a basic modern QSS style to the table
        self.table_view.setStyleSheet("""
            QTableView {
                background-color: #f8f9fa;
                alternate-background-color: #ffffff;
                selection-background-color: #0d6efd;
                border: 1px solid #dee2e6;
            }
            QHeaderView::section {
                background-color: #e9ecef;
                padding: 4px;
                border: 1px solid #dee2e6;
                font-weight: bold;
            }
        """)
        self.table_view.setAlternatingRowColors(True)

        self.left_layout.addWidget(self.upload_button)
        self.left_layout.addWidget(self.fetch_button)
        self.left_layout.addWidget(self.table_view)

        # --- Right Pane: Integrated PDF Viewer ---
        self.right_pane = QWidget()
        self.right_layout = QVBoxLayout(self.right_pane)
        self.right_layout.setContentsMargins(0, 0, 0, 0)

        self.viewer_label = QLabel("Select a document from the docket to view it here.")
        self.viewer_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.viewer_label.setStyleSheet("color: #6c757d; font-style: italic;")

        self.web_view = QWebEngineView()
        self.web_view.settings().setAttribute(
            QWebEngineSettings.WebAttribute.PdfViewerEnabled, True
        )
        self.web_view.settings().setAttribute(
            QWebEngineSettings.WebAttribute.PluginsEnabled, True
        )
        self.web_view.hide()  # Hide until a document is selected

        self.right_layout.addWidget(self.viewer_label)
        self.right_layout.addWidget(self.web_view)

        # Add panes to splitter and set initial sizing ratio (40% left, 60% right)
        self.splitter.addWidget(self.left_pane)
        self.splitter.addWidget(self.right_pane)
        self.splitter.setSizes([400, 600])

        # --- Signal Wiring ---
        self.fetch_button.clicked.connect(self.document_fetcher.start)
        self.document_fetcher.success_signal.connect(self.on_documents_fetched)
        self.upload_button.clicked.connect(self._select_and_upload_file)
        self.table_view.doubleClicked.connect(self._on_row_double_clicked)

        # Fetch documents on load
        self.document_fetcher.start()

    def _select_and_upload_file(self) -> None:
        dialog = UploadDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted and dialog.file_path:
            self.upload_button.setEnabled(False)
            self.upload_button.setText("Uploading to SeaweedFS...")

            self.uploader = DocumentUploaderThread(
                self.api_client,
                dialog.file_path,
                dialog.case_number_input.text().strip(),
                dialog.client_name_input.text().strip(),
                self,
            )
            self.uploader.success_signal.connect(self._on_upload_success)
            self.uploader.error_signal.connect(self._on_upload_error)
            self.uploader.start()

    def _on_upload_success(self) -> None:
        self.upload_button.setEnabled(True)
        self.upload_button.setText("Upload Legal Document")
        self.document_fetcher.start()

    def _on_upload_error(self, error: str) -> None:
        self.upload_button.setEnabled(True)
        self.upload_button.setText("Upload Legal Document")
        QMessageBox.critical(
            self, "Upload Failed", f"Could not upload document:\n{error}"
        )

    def on_documents_fetched(self, data: list[dict[str, Any]]) -> None:
        model = DocumentTableModel(data)
        self.table_view.setModel(model)
        self.table_view.resizeColumnsToContents()

    def _on_row_double_clicked(self, index: QModelIndex) -> None:
        id_index = index.siblingAtColumn(3)
        document_id = id_index.data()

        if document_id:
            self.viewer_label.hide()
            self.web_view.show()
            url = QUrl(f"http://127.0.0.1:8000/api/v1/documents/{document_id}/stream")
            self.web_view.setUrl(url)
