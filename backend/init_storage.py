import boto3  # type: ignore
from botocore.client import Config  # type: ignore

# Ensure these keys match the values in your backend/.env file
s3 = boto3.client(
    "s3",
    endpoint_url="http://127.0.0.1:8333",
    aws_access_key_id="admin",
    aws_secret_access_key="admin_secret",
    config=Config(signature_version="s3v4"),
)

bucket_name = "legaldms"
s3.create_bucket(Bucket=bucket_name)
print(f"Bucket '{bucket_name}' created successfully!")
