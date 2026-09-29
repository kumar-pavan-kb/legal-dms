from PySide6.QtWidgets import (
    QFileDialog,
    QLabel,
    QMainWindow,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ..viewmodels.main_viewmodel import MainViewModel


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
        self.upload_button = QPushButton("Upload Document")
        self.upload_button.clicked.connect(self._choose_document)

        layout.addWidget(self.welcome_label)
        layout.addWidget(self.upload_button)
        layout.addStretch()
        self.setCentralWidget(content)

    def _choose_document(self, checked: bool = False) -> None:
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Document",
            "",
            "Documents (*.pdf *.docx *.txt)",
        )
        if file_path:
            self._view_model.upload_document(file_path)
