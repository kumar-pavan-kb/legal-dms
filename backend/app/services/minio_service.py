import os
from collections.abc import AsyncGenerator

import aioboto3  # type: ignore
from fastapi import UploadFile

S3_ENDPOINT = os.getenv("S3_ENDPOINT", "http://localhost:8333")
S3_ACCESS_KEY = os.getenv("S3_ACCESS_KEY", "admin")
S3_SECRET_KEY = os.getenv("S3_SECRET_KEY", "admin_secret")
BUCKET_NAME = os.getenv("BUCKET_NAME", "legal-docs")


async def upload_document_stream(file: UploadFile, unique_file_id: str) -> None:
    """Stream a document to SeaweedFS through its S3-compatible API."""
    safe_content_type = file.content_type or "application/octet-stream"
    await file.seek(0)

    session = aioboto3.Session()
    async with session.client(  # type: ignore
        "s3",
        endpoint_url=S3_ENDPOINT,
        aws_access_key_id=S3_ACCESS_KEY,
        aws_secret_access_key=S3_SECRET_KEY,
    ) as s3_client:
        await s3_client.upload_fileobj(  # type: ignore
            file.file,
            BUCKET_NAME,
            unique_file_id,
            ExtraArgs={"ContentType": safe_content_type},
        )


async def download_document_stream(unique_file_id: str) -> AsyncGenerator[bytes, None]:
    """Stream a document in chunks from SeaweedFS."""
    session = aioboto3.Session()
    async with session.client(  # type: ignore
        "s3",
        endpoint_url=S3_ENDPOINT,
        aws_access_key_id=S3_ACCESS_KEY,
        aws_secret_access_key=S3_SECRET_KEY,
    ) as s3_client:
        response = await s3_client.get_object(Bucket=BUCKET_NAME, Key=unique_file_id)

        # Yield the file in 64KB chunks directly from the SeaweedFS stream
        async for chunk in response["Body"].iter_chunks(65536):
            yield chunk
