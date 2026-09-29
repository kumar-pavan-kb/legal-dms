from collections.abc import Mapping
from typing import Any


class Session:
    def __init__(self) -> None:
        self._current_user: dict[str, Any] | None = None

    @property
    def current_user(self) -> dict[str, Any] | None:
        return self._current_user

    @property
    def is_authenticated(self) -> bool:
        return self._current_user is not None

    def set_user(self, user: Mapping[str, Any]) -> None:
        self._current_user = dict(user)

    def clear(self) -> None:
        self._current_user = None


session = Session()
