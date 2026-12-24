import boto3
from botocore.exceptions import ClientError

from app.config import settings


def get_s3_client():
    return boto3.client(
        "s3",
        endpoint_url=settings.minio_endpoint,
        aws_access_key_id=settings.aws_access_key_id,
        aws_secret_access_key=settings.aws_secret_access_key,
        region_name=settings.aws_default_region,
    )


def ensure_bucket(client):
    bucket = settings.s3_bucket

    try:
        client.head_bucket(Bucket=bucket)
    except ClientError as error:
        code = error.response.get("Error", {}).get("Code", "")

        if code in ("404", "NoSuchBucket", "NotFound"):
            client.create_bucket(Bucket=bucket)
        else:
            raise


def upload_file(client, file_key: str, content: bytes, content_type: str):
    client.put_object(
        Bucket=settings.s3_bucket,
        Key=file_key,
        Body=content,
        ContentType=content_type,
    )


def delete_file(client, file_key: str):
    client.delete_object(
        Bucket=settings.s3_bucket,
        Key=file_key,
    )