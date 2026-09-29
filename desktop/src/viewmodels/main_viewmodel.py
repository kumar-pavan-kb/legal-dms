import zstandard
from PySide6.QtCore import QObject, Slot


class MainViewModel(QObject):
    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.welcome_message = "Welcome to Legal DMS"

    @Slot(str)
    def upload_document(self, file_path: str) -> None:
        with open(file_path, "rb") as document_file:
            original_bytes = document_file.read()

        compressed_bytes = zstandard.ZstdCompressor().compress(original_bytes)
        print(
            f"Original size: {len(original_bytes)} bytes; "
            f"compressed size: {len(compressed_bytes)} bytes"
        )
