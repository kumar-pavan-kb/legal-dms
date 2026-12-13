import io
import uuid
from typing import Annotated

import zstandard as zstd
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.document import Document
from app.schemas.doc_schema import DocumentResponse

# Import your SeaweedFS streaming service
from app.services.minio_service import (
    delete_document_stream,
    download_document_stream,
    upload_document_stream,
)

router = APIRouter(tags=["Documents"])


@router.post("/upload", response_model=DocumentResponse)
@router.post("/", response_model=DocumentResponse)
async def upload_new_document(
    # This line tells FastAPI to generate a "Choose File" button in Swagger UI
    file: Annotated[UploadFile, File(...)],
    db: Annotated[AsyncSession, Depends(get_db)],
    case_number: Annotated[str | None, Form()] = None,
    client_name: Annotated[str | None, Form()] = None,
):
    """Compresses a file with Zstandard, streams to SeaweedFS, and saves metadata."""

    # 1. Generate a cryptographically unique ID for the file
    unique_id = str(uuid.uuid4())

    # 2. Read and compress the file data
    raw_data = await file.read()
    original_mb = len(raw_data) / (1024 * 1024)

    compressor = zstd.ZstdCompressor(level=3)
    compressed_data = compressor.compress(raw_data)
    compressed_mb = len(compressed_data) / (1024 * 1024)

    # 3. Print the live terminal report
    savings = 100 - ((compressed_mb / original_mb) * 100) if original_mb > 0 else 0
    print("\n--- 🗜️ ZSTANDARD COMPRESSION REPORT ---")
    print(f"📄 File: {file.filename}")
    print(f"📊 Original Size:   {original_mb:.2f} MB")
    print(f"📦 Compressed Size: {compressed_mb:.2f} MB")
    print(f"📉 Space Saved:     {savings:.2f}%")
    print("--------------------------------------\n")

    # 4. Inject the compressed bytes back into the FastAPI UploadFile object
    # This trick allows minio_service.py to read the compressed data normally
    file.file = io.BytesIO(compressed_data)
    file.size = len(compressed_data)
    # Append .zst to the filename so the system knows it is compressed
    file.filename = f"{file.filename}.zst"

    # 5. Stream the compressed file into SeaweedFS
    try:
        await upload_document_stream(file, unique_id)
    except Exception as e:  # noqa: BLE001
        print(f"❌ SEAWEEDFS UPLOAD ERROR: {e!s}")
        raise HTTPException(
            status_code=500, detail=f"Failed to stream file to SeaweedFS: {e!s}"
        )

    # 6. Save the metadata to PostgreSQL (Now marked as compressed!)
    new_doc = Document(
        filename=file.filename,
        seaweedfs_file_id=unique_id,
        is_compressed=True,
        case_number=case_number,
        client_name=client_name,
    )

    db.add(new_doc)
    await db.commit()
    await db.refresh(new_doc)

    return new_doc


@router.get("/", response_model=list[DocumentResponse])
async def get_documents(db: Annotated[AsyncSession, Depends(get_db)]):
    """Fetch all documents to populate the desktop UI table."""
    result = await db.execute(select(Document))
    return result.scalars().all()


@router.get("/{document_id}/stream")
async def stream_document(
    document_id: int, db: Annotated[AsyncSession, Depends(get_db)]
):
    """Fetch docket metadata, pull from SeaweedFS, and stream decompressed bytes."""
    result = await db.execute(select(Document).where(Document.id == document_id))
    doc = result.scalar_one_or_none()

    if not doc:
        raise HTTPException(status_code=404, detail="Docket not found")

    raw_stream = download_document_stream(doc.seaweedfs_file_id)

    async def decompressed_generator():
        decompressor = zstd.ZstdDecompressor().decompressobj()
        async for chunk in raw_stream:
            data = decompressor.decompress(chunk)
            if data:
                yield data
        tail = decompressor.flush()
        if tail:
            yield tail

    final_stream = decompressed_generator() if doc.is_compressed else raw_stream
    clean_filename = doc.filename.replace(".zst", "")
    content_type = (
        "application/pdf"
        if clean_filename.lower().endswith(".pdf")
        else "application/octet-stream"
    )

    return StreamingResponse(
        final_stream,
        media_type=content_type,
        headers={
            "Content-Disposition": f'inline; filename="{clean_filename}"',
        },
    )


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(
    document_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> None:
    result = await db.execute(select(Document).where(Document.id == document_id))
    document = result.scalar_one_or_none()
    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )

    await delete_document_stream(document.seaweedfs_file_id)
    await db.delete(document)
    await db.commit()
