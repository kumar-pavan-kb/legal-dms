from app.core.database import session_factory
from app.models.document import Document
from app.schemas.doc_schema import DocumentCreate, DocumentResponse
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter(tags=["Documents"])


async def get_db():
    """Dependency to safely yield a database session for each request."""
    async with session_factory() as session:
        try:
            yield session
        finally:
            await session.close()


@router.post("/", response_model=DocumentResponse)
async def register_document(doc_in: DocumentCreate, db: AsyncSession = Depends(get_db)):
    """Saves document metadata to PostgreSQL."""
    new_doc = Document(
        filename=doc_in.filename,
        seaweedfs_file_id=doc_in.seaweedfs_file_id,
        is_compressed=doc_in.is_compressed,
    )

    db.add(new_doc)
    await db.commit()
    await db.refresh(new_doc)

    return new_doc
