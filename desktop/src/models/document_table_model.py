from typing import Any

from PySide6.QtCore import (
    QAbstractTableModel,
    QModelIndex,
    QPersistentModelIndex,
    Qt,
)


class DocumentTableModel(QAbstractTableModel):
    HEADERS = (
        "Filename",
        "Case Number",
        "Client Name",
        "Upload Date",
        "Compressed",
        "ID",
    )
    DATA_KEYS = (
        "filename",
        "case_number",
        "client_name",
        "upload_date",
        "is_compressed",
        "id",
    )

    def __init__(
        self,
        documents: list[dict[str, Any]],
        parent: Any | None = None,
    ) -> None:
        super().__init__(parent)
        self._documents = documents

    def rowCount(
        self, parent: QModelIndex | QPersistentModelIndex | None = None
    ) -> int:
        if parent is not None and parent.isValid():
            return 0
        return len(self._documents)

    def columnCount(
        self, parent: QModelIndex | QPersistentModelIndex | None = None
    ) -> int:
        if parent is not None and parent.isValid():
            return 0
        return len(self.HEADERS)

    def data(
        self,
        index: QModelIndex | QPersistentModelIndex,
        role: int = Qt.ItemDataRole.DisplayRole,
    ) -> Any:
        if (
            not index.isValid()
            or role != Qt.ItemDataRole.DisplayRole
            or index.row() >= len(self._documents)
            or index.column() >= len(self.DATA_KEYS)
        ):
            return None
        value = self._documents[index.row()].get(self.DATA_KEYS[index.column()])
        return "" if value is None else value

    def headerData(
        self,
        section: int,
        orientation: Qt.Orientation,
        role: int = Qt.ItemDataRole.DisplayRole,
    ) -> Any | None:
        if role != Qt.ItemDataRole.DisplayRole:
            return None
        if orientation == Qt.Orientation.Horizontal and 0 <= section < len(
            self.HEADERS
        ):
            return self.HEADERS[section]
        return None

    def get_document_id(self, row: int) -> int | None:
        if 0 <= row < len(self._documents):
            doc_id = self._documents[row].get("id")
            return int(doc_id) if doc_id is not None else None
        return None

    def get_document_name(self, row: int) -> str:
        if 0 <= row < len(self._documents):
            return str(self._documents[row].get("filename", "this document"))
        return "this document"
