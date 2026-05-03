import os

import boto3
from botocore.config import Config


def get_sqs_client():
    return boto3.client(
        "sqs",
        endpoint_url="http://elasticmq:9324",
        region_name="us-east-1",
        aws_access_key_id="test",
        aws_secret_access_key="test",
        use_ssl=False,
        verify=False,
        config=Config(
            parameter_validation=False,
            signature_version="v4",
            retries={"max_attempts": 0},
        ),
    )
