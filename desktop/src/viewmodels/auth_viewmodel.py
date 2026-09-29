from collections.abc import Mapping
from typing import Any

import httpx
from PySide6.QtCore import QObject, QRunnable, QThreadPool, Signal, Slot

from ..core.session import Session, session
from ..network.api_client import ApiClient, api_client


class _LoginWorkerSignals(QObject):
    succeeded = Signal(dict)
    failed = Signal(str)
    finished = Signal(object)


class _LoginWorker(QRunnable):
    def __init__(self, client: ApiClient, username: str, password: str) -> None:
        super().__init__()
        self.client = client
        self.username = username
        self.password = password
        self.signals = _LoginWorkerSignals()

    @Slot()
    def run(self) -> None:
        try:
            response = self.client.post(
                "/login", json={"username": self.username, "password": self.password}
            )
            response.raise_for_status()
            payload = response.json()
            if not isinstance(payload, dict):
                raise ValueError("The server returned an invalid login response.")
            self.signals.succeeded.emit(payload)
        except httpx.HTTPStatusError as error:
            self.signals.failed.emit(self._response_error(error.response))
        except httpx.RequestError:
            self.signals.failed.emit(
                "Unable to connect to the server. Check your connection and try again."
            )
        except (ValueError, TypeError):
            self.signals.failed.emit("The server returned an invalid login response.")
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
        return f"Login failed (HTTP {response.status_code})."


class AuthViewModel(QObject):
    login_started = Signal()
    login_succeeded = Signal(dict)
    login_failed = Signal(str)

    def __init__(
        self,
        client: ApiClient | None = None,
        user_session: Session | None = None,
        parent: QObject | None = None,
    ) -> None:
        super().__init__(parent)
        self._client = client or api_client
        self._session = user_session or session
        self._workers: set[_LoginWorker] = set()

    def login(self, username: str, password: str) -> None:
        username = username.strip()
        if not username or not password:
            self.login_failed.emit("Enter your username and password.")
            return

        worker = _LoginWorker(self._client, username, password)
        worker.signals.succeeded.connect(self._handle_login_success)
        worker.signals.failed.connect(self.login_failed)
        worker.signals.finished.connect(self._forget_worker)
        self._workers.add(worker)
        self.login_started.emit()
        QThreadPool.globalInstance().start(worker)

    @Slot(dict)
    def _handle_login_success(self, payload: dict[str, Any]) -> None:
        token = payload.get("access_token") or payload.get("token")
        if not isinstance(token, str) or not token.strip():
            self.login_failed.emit(
                "The server response did not include an access token."
            )
            return

        user = payload.get("user")
        if not isinstance(user, Mapping):
            user = {
                key: value
                for key, value in payload.items()
                if key not in {"access_token", "token", "token_type"}
            }

        self._client.set_token(token)
        self._session.set_user(user)
        self.login_succeeded.emit(payload)

    @Slot(object)
    def _forget_worker(self, worker: _LoginWorker) -> None:
        self._workers.discard(worker)
