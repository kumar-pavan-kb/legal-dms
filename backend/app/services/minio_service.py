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
        config=s3_config,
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
        config=s3_config,
    ) as s3_client:
        response = await s3_client.get_object(Bucket=BUCKET_NAME, Key=unique_file_id)

        async for chunk in response["Body"].iter_chunks(65536):
            yield chunk


async def delete_document_stream(unique_file_id: str) -> None:
    """Delete a stored object from SeaweedFS (ignores already-missing keys)."""
    session = aioboto3.Session()
    async with session.client(  # type: ignore
        "s3",
        endpoint_url=S3_ENDPOINT,
        aws_access_key_id=S3_ACCESS_KEY,
        aws_secret_access_key=S3_SECRET_KEY,
        config=s3_config,
    ) as s3_client:
        try:
            await s3_client.delete_object(Bucket=BUCKET_NAME, Key=unique_file_id)
        except ClientError as exc:
            error_code = exc.response.get("Error", {}).get("Code", "")
            if error_code not in ("NoSuchKey", "404"):
                raise
