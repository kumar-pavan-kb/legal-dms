import asyncio

from PySide6.QtCore import QThread, Signal

from ..network.api_client import ApiClient


class DocumentFetcherThread(QThread):
    success_signal = Signal(list)
    error_signal = Signal(str)

    def __init__(self, client: ApiClient) -> None:
        super().__init__()
        self._client = client

    def run(self) -> None:
        try:
            documents = asyncio.run(self._client.get_documents())
            self.success_signal.emit(documents)
        except Exception as error:  # noqa: BLE001
            self.error_signal.emit(str(error))
