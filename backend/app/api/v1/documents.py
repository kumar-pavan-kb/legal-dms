import uuid
from typing import Annotated

from app.core.database import session_factory
from app.models.document import Document
from app.schemas.doc_schema import DocumentResponse

# Import your SeaweedFS streaming service
from app.services.minio_service import upload_document_stream
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter(tags=["Documents"])


async def get_db():
    """Dependency to safely yield a database session for each request."""
    async with session_factory() as session:
        try:
            yield session
        finally:
            await session.close()


@router.post("/upload", response_model=DocumentResponse)
@router.post("/", response_model=DocumentResponse)
async def upload_new_document(
    # This line tells FastAPI to generate a "Choose File" button in Swagger UI
    file: Annotated[UploadFile, File(...)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Streams a physical file to SeaweedFS and saves metadata to PostgreSQL."""

    # 1. Generate a cryptographically unique ID for the file
    unique_id = str(uuid.uuid4())

    # 2. Stream the file into SeaweedFS
    try:
        await upload_document_stream(file, unique_id)
    except Exception as e:  # noqa: BLE001
        raise HTTPException(
            status_code=500, detail=f"Failed to stream file to SeaweedFS: {e!s}"
        )

    # 3. Save the metadata to PostgreSQL
    new_doc = Document(
        filename=file.filename, seaweedfs_file_id=unique_id, is_compressed=False
    )

    db.add(new_doc)
    await db.commit()
    await db.refresh(new_doc)

    return new_doc
