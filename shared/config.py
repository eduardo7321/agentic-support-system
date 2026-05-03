from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # AWS
    AWS_ENDPOINT_URL: str
    AWS_REGION: str

    # SQS
    QUEUE_URL: str
    SQS_DLQ_URL: str
    SQS_QUEUE_NAME: str

    # DynamoDB
    DYNAMODB_ENDPOINT: str

    # Chroma
    CHROMA_HOST: str
    CHROMA_PORT: int

    class Config:
        env_file = ".env"


settings = Settings()
