import json
import os

from shared.sqs_client import get_sqs_client

queue_url = os.getenv("SQS_QUEUE_URL", "http://elasticmq:9324/queue/agent-queue")

sqs = get_sqs_client()


# Cria a fila se não existir
def ensure_queue():
    try:
        sqs.create_queue(QueueName="agent-queue")
        print("✅ Fila 'agent-queue' criada com sucesso")
    except Exception as e:
        print(f"⚠️ Erro ao criar fila (pode já existir): {e}")


ensure_queue()


def send_message(payload: dict):
    sqs.send_message(QueueUrl=queue_url, MessageBody=json.dumps(payload))
