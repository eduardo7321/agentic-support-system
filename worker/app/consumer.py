import json
import os
import sys
import time
from datetime import datetime

import boto3
from botocore.config import Config

from app.graph.router import router
from shared.dynamodb_client import DynamoDBClient
from shared.models.chat_history import ChatInteraction, ChatStatus

queue_url = "http://elasticmq:9324/queue/agent-queue"
dynamodb = DynamoDBClient()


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
        result = router.invoke(state)  # Isso retorna o estado FINAL do LangGraph

        # 🔥 CORREÇÃO: O resultado é o estado inteiro, que tem a chave "response"
        print(f"🔍 [DEBUG] LangGraph result: {result}", flush=True)

        # Agora extrai do estado
        if isinstance(result, dict):
            # O resultado do agente está em result["response"]
            agent_result = result.get("response", {})

            if isinstance(agent_result, dict):
                response_text = agent_result.get("response", str(agent_result))
                agent_type = agent_result.get("agent", "unknown")
                model_used = agent_result.get("model", "openai")
            else:
                response_text = str(agent_result)
                agent_type = result.get("agent_type", "unknown")
                model_used = "openai"

            return {
                "success": True,
                "response": response_text,
                "agent_type": agent_type,
                "model_used": model_used,
            }
        else:
            return {
                "success": False,
                "error": f"Resultado inesperado: {type(result)}",
                "agent_type": "error",
            }

    except Exception as e:
        print(f"❌ Erro no LangGraph: {e}", flush=True)
        return {
            "success": False,
            "error": str(e),
            "agent_type": "error",
        }


def process_and_save(correlation_id: str, user_id: str, user_message: str):
    """Processa a mensagem E salva o resultado no DynamoDB"""

    start_time = time.time()

    try:
        # Processa com LangGraph
        result = process_message_with_langgraph(user_message, user_id)

        processing_time_ms = int((time.time() - start_time) * 1000)

        # Cria interação com o resultado
        if result["success"]:
            interaction = ChatInteraction(
                correlation_id=correlation_id,
                user_id=user_id,
                user_message=user_message,
                status=ChatStatus.COMPLETED,
                agent_type=result["agent_type"],
                response=result["response"],
                model_used=result.get("model_used"),
                processing_time_ms=processing_time_ms,
                updated_at=datetime.now(),
            )
            print(
                f"✅ [SUCCESS] {correlation_id} - {processing_time_ms}ms - Agent: {result['agent_type']}",
                flush=True,
            )
        else:
            interaction = ChatInteraction(
                correlation_id=correlation_id,
                user_id=user_id,
                user_message=user_message,
                status=ChatStatus.FAILED,
                error_message=result.get("error", "Unknown error"),
                agent_type=result["agent_type"],
                processing_time_ms=processing_time_ms,
                updated_at=datetime.now(),
            )
            print(f"❌ [ERROR] {correlation_id} - {result.get('error')}", flush=True)

        # Salva no DynamoDB
        if not dynamodb.save(interaction):
            print(
                f"⚠️ [WARN] Falha ao salvar no DynamoDB: {correlation_id}", flush=True
            )

    except Exception as e:
        processing_time_ms = int((time.time() - start_time) * 1000)

        # Salva como failed
        interaction = ChatInteraction(
            correlation_id=correlation_id,
            user_id=user_id,
            user_message=user_message,
            status=ChatStatus.FAILED,
            error_message=f"Worker exception: {str(e)}",
            agent_type="error",
            processing_time_ms=processing_time_ms,
            updated_at=datetime.now(),
        )
        dynamodb.save(interaction)
        print(f"💥 [CRITICAL] {correlation_id} - {str(e)}", flush=True)
        raise  # Re-raise para o SQS gerenciar retry


def consume():
    print("⏳ Waiting for ElasticMQ...", flush=True)
    time.sleep(10)

    create_queue()

    print("🚀 Worker started with LangGraph + DynamoDB!", flush=True)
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

                    # Processa e salva no DynamoDB
                    correlation_id = body.get("correlation_id")
                    user_id = body.get("user_id")
                    message = body.get("message")

                    process_and_save(correlation_id, user_id, message)

                    # Só deleta se processou com sucesso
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
