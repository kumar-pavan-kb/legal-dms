from PySide6.QtWidgets import (
    QLabel,
    QMainWindow,
    QVBoxLayout,
    QWidget,
)

from ..viewmodels.main_viewmodel import MainViewModel
from ..views.document_view import DocumentView


class MainWindow(QMainWindow):
    def __init__(
        self, view_model: MainViewModel | None = None, parent: QWidget | None = None
    ) -> None:
        super().__init__(parent)
        self._view_model = view_model or MainViewModel(parent=self)
        self._build_ui()

    def _build_ui(self) -> None:
        self.setWindowTitle("Legal DMS")
        self.resize(800, 600)

        content = QWidget(self)
        layout = QVBoxLayout(content)
        layout.setContentsMargins(32, 32, 32, 32)
        layout.setSpacing(16)

        self.welcome_label = QLabel(self._view_model.welcome_message)
        document_view = DocumentView(content)

        layout.addWidget(self.welcome_label)
        layout.addWidget(document_view)
        layout.addStretch()
        self.setCentralWidget(content)
