from pathlib import Path
from typing import Any

from PySide6.QtCore import (
    QModelIndex,
    QSortFilterProxyModel,
    Qt,
    QThread,
    QUrl,
    Signal,
)
from PySide6.QtWebEngineCore import QWebEngineSettings
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import (
    QAbstractItemView,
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


class DocumentDeleterThread(QThread):
    success_signal = Signal(int)
    error_signal = Signal(str)

    def __init__(
        self,
        client: ApiClient,
        document_id: int,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._client = client
        self.document_id = document_id

    def run(self) -> None:
        try:
            response = self._client.delete_document(self.document_id)
            response.raise_for_status()
            self.success_signal.emit(self.document_id)
        except Exception as error:  # noqa: BLE001
            self.error_signal.emit(str(error))


class UploadDialog(QDialog):
    def __init__(self, parent: QWidget | None = None) -> None:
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
        self.ok_button = self.buttons.button(QDialogButtonBox.StandardButton.Ok)
        if self.ok_button is not None:
            self.ok_button.setEnabled(False)
        layout.addWidget(self.buttons)

        self.file_btn.clicked.connect(self.browse_file)
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)

    def browse_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Select PDF", "", "PDF Files (*.pdf);;All Files (*)"
        )
        if path:
            self.file_path = path
            self.file_label.setText(Path(path).name)
            if self.ok_button is not None:
                self.ok_button.setEnabled(True)

    def accept(self) -> None:
        if not self.file_path:
            QMessageBox.warning(
                self,
                "Missing Document",
                "Please click Browse... and select a PDF file before uploading.",
            )
            return
        super().accept()


class DocumentView(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)

        self.api_client = ApiClient()
        self.document_fetcher = DocumentFetcherThread(self.api_client)
        self._active_document_id: int | None = None

        # Main Splitter Layout
        self.main_layout = QVBoxLayout(self)
        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        self.main_layout.addWidget(self.splitter)

        # --- Left Pane: Controls, Search & Table ---
        self.left_pane = QWidget()
        self.left_layout = QVBoxLayout(self.left_pane)
        self.left_layout.setContentsMargins(0, 0, 0, 0)

        self.upload_button = QPushButton("Upload Legal Document")

        action_row = QHBoxLayout()
        self.fetch_button = QPushButton("Refresh Docket")
        self.delete_button = QPushButton("Delete Selected")
        action_row.addWidget(self.fetch_button)
        action_row.addWidget(self.delete_button)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText(
            "Filter by filename, case number, or client..."
        )
        self.search_input.setClearButtonEnabled(True)

        self.source_model = DocumentTableModel([])
        self.proxy_model = QSortFilterProxyModel(self)
        self.proxy_model.setSourceModel(self.source_model)
        self.proxy_model.setFilterCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.proxy_model.setFilterKeyColumn(-1)

        self.table_view = QTableView()
        self.table_view.setModel(self.proxy_model)
        self.table_view.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )
        self.table_view.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )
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
        self.left_layout.addLayout(action_row)
        self.left_layout.addWidget(self.search_input)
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
        self.web_view.hide()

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
        self.delete_button.clicked.connect(self._confirm_and_delete_selected)
        self.search_input.textChanged.connect(self.proxy_model.setFilterFixedString)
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

    def _confirm_and_delete_selected(self) -> None:
        proxy_index = self.table_view.currentIndex()
        if not proxy_index.isValid():
            QMessageBox.information(
                self, "No Selection", "Select a document row to delete first."
            )
            return

        source_index = self.proxy_model.mapToSource(proxy_index)
        source_row = source_index.row()
        document_id = self.source_model.get_document_id(source_row)
        if document_id is None:
            return

        filename = self.source_model.get_document_name(source_row)
        reply = QMessageBox.question(
            self,
            "Confirm Permanent Deletion",
            f"Permanently delete '{filename}' from SeaweedFS and the database?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        self.delete_button.setEnabled(False)
        self.delete_button.setText("Deleting...")

        self.deleter = DocumentDeleterThread(self.api_client, document_id, self)
        self.deleter.success_signal.connect(self._on_delete_success)
        self.deleter.error_signal.connect(self._on_delete_error)
        self.deleter.start()

    def _on_delete_success(self, deleted_id: int) -> None:
        self.delete_button.setEnabled(True)
        self.delete_button.setText("Delete Selected")

        if self._active_document_id == deleted_id:
            self._active_document_id = None
            self.web_view.setUrl(QUrl("about:blank"))
            self.web_view.hide()
            self.viewer_label.show()

        self.document_fetcher.start()

    def _on_delete_error(self, error: str) -> None:
        self.delete_button.setEnabled(True)
        self.delete_button.setText("Delete Selected")
        QMessageBox.critical(
            self, "Deletion Failed", f"Could not delete document:\n{error}"
        )

    def on_documents_fetched(self, data: list[dict[str, Any]]) -> None:
        self.source_model = DocumentTableModel(data)
        self.proxy_model.setSourceModel(self.source_model)
        self.table_view.resizeColumnsToContents()

    def _on_row_double_clicked(self, index: QModelIndex) -> None:
        source_index = self.proxy_model.mapToSource(index)
        document_id = self.source_model.get_document_id(source_index.row())

        if document_id is not None:
            self._active_document_id = document_id
            self.viewer_label.hide()
            self.web_view.show()
            url = QUrl(f"http://127.0.0.1:8000/api/v1/documents/{document_id}/stream")
            self.web_view.setUrl(url)
