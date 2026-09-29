from typing import Any

from PySide6.QtCore import Signal, Slot
from PySide6.QtWidgets import (
    QDialog,
    QFormLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
)

from ..viewmodels.auth_viewmodel import AuthViewModel


class LoginDialog(QDialog):
    login_success = Signal(dict)

    def __init__(
        self, view_model: AuthViewModel | None = None, parent: QDialog | None = None
    ) -> None:
        super().__init__(parent)
        self._view_model = view_model or AuthViewModel(parent=self)
        self._build_ui()
        self._connect_view_model()

    def _build_ui(self) -> None:
        self.setWindowTitle("Sign in | Legal DMS")
        self.setModal(True)
        self.setMinimumWidth(390)
        self.setStyleSheet(
            """
			QDialog {
				background-color: #20272d;
				color: #edf1ef;
			}
			QLabel#heading {
				color: #f4f6f5;
				font-size: 22px;
				font-weight: 600;
			}
			QLabel#subheading {
				color: #aeb8b4;
				font-size: 13px;
			}
			QLabel#loginError {
				color: #ff9b88;
			}
			QLineEdit {
				min-height: 20px;
				padding: 9px 10px;
				color: #f4f6f5;
				background-color: #2a3339;
				border: 1px solid #45534f;
				border-radius: 4px;
			}
			QLineEdit:focus {
				border-color: #74c6a2;
			}
			QPushButton {
				min-height: 40px;
				color: #10241c;
				background-color: #74c6a2;
				border: none;
				border-radius: 4px;
				font-weight: 600;
			}
			QPushButton:hover {
				background-color: #8bd4b3;
			}
			QPushButton:disabled {
				color: #89958f;
				background-color: #3c4944;
			}
			"""
        )

        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 28, 30, 28)
        layout.setSpacing(14)

        heading = QLabel("Legal DMS")
        heading.setObjectName("heading")
        subheading = QLabel("Sign in to your workspace")
        subheading.setObjectName("subheading")
        layout.addWidget(heading)
        layout.addWidget(subheading)

        form = QFormLayout()
        form.setVerticalSpacing(12)
        self.username_input = QLineEdit()
        self.username_input.setObjectName("usernameInput")
        self.username_input.setPlaceholderText("Username")
        self.username_input.setAccessibleName("Username")

        self.password_input = QLineEdit()
        self.password_input.setObjectName("passwordInput")
        self.password_input.setPlaceholderText("Password")
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.password_input.setAccessibleName("Password")

        form.addRow("Username", self.username_input)
        form.addRow("Password", self.password_input)
        layout.addLayout(form)

        self.error_label = QLabel()
        self.error_label.setObjectName("loginError")
        self.error_label.setWordWrap(True)
        self.error_label.setVisible(False)
        layout.addWidget(self.error_label)

        self.login_button = QPushButton("Sign in")
        self.login_button.setDefault(True)
        layout.addWidget(self.login_button)

        self.username_input.returnPressed.connect(self.password_input.setFocus)
        self.password_input.returnPressed.connect(self._submit_login)
        self.login_button.clicked.connect(self._submit_login)

    def _connect_view_model(self) -> None:
        self._view_model.login_started.connect(self._on_login_started)
        self._view_model.login_failed.connect(self._on_login_failed)
        self._view_model.login_succeeded.connect(self._on_login_succeeded)

    @Slot()
    def _submit_login(self) -> None:
        self.error_label.clear()
        self.error_label.setVisible(False)
        self._view_model.login(self.username_input.text(), self.password_input.text())

    @Slot()
    def _on_login_started(self) -> None:
        self.login_button.setEnabled(False)
        self.login_button.setText("Signing in...")
        self.username_input.setEnabled(False)
        self.password_input.setEnabled(False)

    @Slot(str)
    def _on_login_failed(self, message: str) -> None:
        self.login_button.setEnabled(True)
        self.login_button.setText("Sign in")
        self.username_input.setEnabled(True)
        self.password_input.setEnabled(True)
        self.error_label.setText(message)
        self.error_label.setVisible(True)
        self.password_input.setFocus()

    @Slot(dict)
    def _on_login_succeeded(self, payload: dict[str, Any]) -> None:
        self.login_success.emit(payload)
        self.accept()
