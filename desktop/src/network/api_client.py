import os
from pathlib import Path
from threading import Lock
from typing import Any, Self

import httpx


class ApiClient:
    _instance: Self | None = None
    _instance_lock = Lock()

    def __new__(cls, *args: Any, **kwargs: Any) -> Self:
        with cls._instance_lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self, base_url: str | None = None, timeout: float = 30.0) -> None:
        if getattr(self, "_initialized", False):
            return

        api_base_url = (
            base_url or os.getenv("LEGAL_DMS_API_URL") or "http://127.0.0.1:8000/api/v1"
        )
        self._client = httpx.Client(base_url=api_base_url.rstrip("/"), timeout=timeout)

        self._token: str | None = None
        self._initialized = True

    @property
    def token(self) -> str | None:
        return self._token

    def set_token(self, token: str | None) -> None:
        self._token = token.strip() if token else None

    def clear_token(self) -> None:
        self._token = None

    def request(self, method: str, url: str, **kwargs: Any) -> httpx.Response:
        headers = httpx.Headers(kwargs.pop("headers", None))
        if self._token:
            headers["Authorization"] = f"Bearer {self._token}"

        request_url = url
        if not url.startswith(("http://", "https://")):
            request_url = url.lstrip("/")

        return self._client.request(method, request_url, headers=headers, **kwargs)

    def get(self, url: str, **kwargs: Any) -> httpx.Response:
        return self.request("GET", url, **kwargs)

    async def get_documents(self) -> list[dict[str, Any]]:
        headers = {}
        if self._token:
            headers["Authorization"] = f"Bearer {self._token}"

        try:
            async with httpx.AsyncClient(
                base_url=str(self._client.base_url), timeout=self._client.timeout
            ) as client:
                response = await client.get("documents/", headers=headers)
                response.raise_for_status()
                return response.json()
        except httpx.HTTPError as error:
            print(f"Error fetching documents: {error}")
            raise

    def post(self, url: str, **kwargs: Any) -> httpx.Response:
        return self.request("POST", url, **kwargs)

    def upload_document(
        self, file_path: str, case_number: str = "", client_name: str = ""
    ) -> httpx.Response:
        path = Path(file_path)
        content_type = {
            ".pdf": "application/pdf",
            ".txt": "text/plain",
        }.get(path.suffix.lower(), "application/octet-stream")

        # Build the form data payload
        data = {}
        if case_number:
            data["case_number"] = case_number
        if client_name:
            data["client_name"] = client_name

        with path.open("rb") as document_file:
            return self.post(
                "documents/",
                files={"file": (path.name, document_file, content_type)},
                data=data,
            )

    def put(self, url: str, **kwargs: Any) -> httpx.Response:
        return self.request("PUT", url, **kwargs)

    def patch(self, url: str, **kwargs: Any) -> httpx.Response:
        return self.request("PATCH", url, **kwargs)

    def delete(self, url: str, **kwargs: Any) -> httpx.Response:
        return self.request("DELETE", url, **kwargs)

    def delete_document(self, document_id: int) -> httpx.Response:
        return self.delete(f"documents/{document_id}")

    def close(self) -> None:
        self._client.close()


api_client = ApiClient()
