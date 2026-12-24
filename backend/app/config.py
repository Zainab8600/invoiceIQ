
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "InvoiceIQ"
    environment: str = "development"

    database_url: str = (
        "postgresql+asyncpg://invoiceiq:invoiceiq@localhost:5432/invoiceiq"
    )

    minio_endpoint: str = "http://localhost:9000"
    s3_bucket: str = "invoices"

    aws_access_key_id: str = "invoiceiq"
    aws_secret_access_key: str = "invoiceiq_minio_password"
    aws_default_region: str = "me-central-1"

    localstack_endpoint: str = "http://localhost:4566"

    # JWT authentication
    jwt_secret_key: str = "development-only-change-this-secret"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
    )


settings = Settings()
