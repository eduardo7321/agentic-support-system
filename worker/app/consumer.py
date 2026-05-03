import json
import os
import sys
import time

import boto3
from botocore.config import Config

from app.graph.router import router

queue_url = "http://elasticmq:9324/queue/agent-queue"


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


sqs = get_sqs_client()


def create_queue():
    try:
        sqs.create_queue(QueueName="agent-queue")
        print("✅ Fila 'agent-queue' criada", flush=True)
    except Exception as e:
        print(f"⚠️ Erro ao criar fila: {e}", flush=True)


def process_message_with_langgraph(message: str, user_id: str):
    """Processa a mensagem usando o router LangGraph"""
    try:
        state = {"message": message, "user_id": user_id}
        result = router.invoke(state)

        # Extrai a resposta
        if "response" in result:
            return result["response"]
        else:
            return {"error": "LangGraph não retornou resposta válida"}
    except Exception as e:
        print(f"❌ Erro no LangGraph: {e}", flush=True)
        return {"error": str(e), "agent": "error"}


def consume():
    print("⏳ Waiting for ElasticMQ...", flush=True)
    time.sleep(10)

    create_queue()

    print("🚀 Worker started with LangGraph!", flush=True)
    print(f"📍 Queue URL: {queue_url}", flush=True)

    while True:
        try:
            response = sqs.receive_message(
                QueueUrl=queue_url,
                MaxNumberOfMessages=1,
                WaitTimeSeconds=10,
            )
            messages = response.get("Messages", [])
            if messages:
                for msg in messages:
                    body = json.loads(msg["Body"])
                    print(f"📩 Mensagem recebida: {body}", flush=True)

                    # Processa com LangGraph
                    user_id = body.get("user_id")
                    message = body.get("message")
                    result = process_message_with_langgraph(message, user_id)

                    print(f"🤖 LangGraph result: {result}", flush=True)

                    sqs.delete_message(
                        QueueUrl=queue_url, ReceiptHandle=msg["ReceiptHandle"]
                    )
            else:
                print("⏳ Nenhuma mensagem na fila", flush=True)
        except Exception as e:
            print(f"❌ Erro no worker: {e}", flush=True)
            time.sleep(5)


if __name__ == "__main__":
    consume()
