import asyncio
import os
from collections.abc import AsyncGenerator

import aioboto3  # type: ignore
from botocore.config import Config  # type: ignore
from botocore.exceptions import ClientError  # type: ignore
from fastapi import UploadFile

raw_endpoint = os.getenv("MINIO_URL", "127.0.0.1:8333")
S3_ENDPOINT = (
    raw_endpoint if raw_endpoint.startswith("http") else f"http://{raw_endpoint}"
)

S3_ACCESS_KEY = os.getenv("MINIO_ROOT_USER", "admin")
S3_SECRET_KEY = os.getenv("MINIO_ROOT_PASSWORD", "admin_secret")
BUCKET_NAME = os.getenv("MINIO_BUCKET_NAME", "legaldms")

s3_config = Config(signature_version="s3v4")


async def ensure_bucket_exists(retries: int = 5, delay: float = 1.5) -> None:
    """Verify the target SeaweedFS S3 bucket exists, creating it on fresh installs."""
    session = aioboto3.Session()
    last_error: Exception | None = None

    for _ in range(retries):
        try:
            async with session.client(  # type: ignore
                "s3",
                endpoint_url=S3_ENDPOINT,
                aws_access_key_id=S3_ACCESS_KEY,
                aws_secret_access_key=S3_SECRET_KEY,
                config=s3_config,
            ) as s3_client:
                try:
                    await s3_client.head_bucket(Bucket=BUCKET_NAME)
                except ClientError:
                    await s3_client.create_bucket(Bucket=BUCKET_NAME)
                return
        except Exception as exc:  # noqa: BLE001
            last_error = exc
            await asyncio.sleep(delay)

    if last_error is not None:
        raise last_error


async def upload_document_stream(file: UploadFile, file_id: str) -> None:
    """Stream an uploaded file object into SeaweedFS."""
    session = aioboto3.Session()
    file.file.seek(0)
    async with session.client(  # type: ignore
        "s3",
        endpoint_url=S3_ENDPOINT,
        aws_access_key_id=S3_ACCESS_KEY,
        aws_secret_access_key=S3_SECRET_KEY,
        config=s3_config,
    ) as s3_client:
        await s3_client.upload_fileobj(file.file, BUCKET_NAME, file_id)


async def download_document_stream(file_id: str) -> AsyncGenerator[bytes, None]:
    """Stream object bytes from SeaweedFS in 64KB chunks."""
    session = aioboto3.Session()
    async with session.client(  # type: ignore
        "s3",
        endpoint_url=S3_ENDPOINT,
        aws_access_key_id=S3_ACCESS_KEY,
        aws_secret_access_key=S3_SECRET_KEY,
        config=s3_config,
    ) as s3_client:
        response = await s3_client.get_object(Bucket=BUCKET_NAME, Key=file_id)
        async with response["Body"] as stream:
            if hasattr(stream, "content"):
                async for chunk in stream.content.iter_chunked(65536):
                    yield chunk
            else:
                data = await stream.read()
                if data:
                    yield data


async def delete_document_stream(file_id: str) -> None:
    """Delete an object from SeaweedFS by its file ID."""
    session = aioboto3.Session()
    async with session.client(  # type: ignore
        "s3",
        endpoint_url=S3_ENDPOINT,
        aws_access_key_id=S3_ACCESS_KEY,
        aws_secret_access_key=S3_SECRET_KEY,
        config=s3_config,
    ) as s3_client:
        await s3_client.delete_object(Bucket=BUCKET_NAME, Key=file_id)
