import os
from typing import List, Optional

import boto3
from botocore.exceptions import ClientError

from .models.chat_history import ChatInteraction


class DynamoDBClient:
    """Cliente para operações com DynamoDB"""

    def __init__(self):
        self.table_name = "chat_history"
        self.endpoint_url = os.getenv("DYNAMODB_ENDPOINT", "http://dynamodb-local:8000")

        # Configuração para ambiente local
        self.dynamodb = boto3.resource(
            "dynamodb",
            endpoint_url=self.endpoint_url,
            region_name="us-east-1",
            aws_access_key_id="test",
            aws_secret_access_key="test",
        )

        self._ensure_table_exists()
        print(f"✅ DynamoDB Client inicializado. Tabela: {self.table_name}", flush=True)

    def _ensure_table_exists(self):
        """Garante que a tabela existe (cria se não existir)"""
        try:
            # Verifica se a tabela já existe
            self.dynamodb.Table(self.table_name).table_status
            print(f"📋 Tabela '{self.table_name}' já existe", flush=True)
            return
        except ClientError:
            pass  # Tabela não existe, vamos criar

        print(f"🔨 Criando tabela '{self.table_name}'...", flush=True)

        try:
            table = self.dynamodb.create_table(
                TableName=self.table_name,
                KeySchema=[
                    {
                        "AttributeName": "correlation_id",
                        "KeyType": "HASH",
                    }  # Partition key
                ],
                AttributeDefinitions=[
                    {"AttributeName": "correlation_id", "AttributeType": "S"}
                ],
                BillingMode="PAY_PER_REQUEST",  # On-demand, não precisa provisionar
            )

            # Aguarda a tabela ficar ativa
            table.wait_until_exists()
            print(f"✅ Tabela '{self.table_name}' criada com sucesso", flush=True)

        except ClientError as e:
            print(f"⚠️ Erro ao criar tabela: {e}", flush=True)

    def save(self, interaction: ChatInteraction) -> bool:
        """Salva ou atualiza uma interação"""
        try:
            table = self.dynamodb.Table(self.table_name)
            item = interaction.to_dynamodb_item()
            table.put_item(Item=item)
            return True
        except Exception as e:
            print(f"❌ Erro ao salvar no DynamoDB: {e}", flush=True)
            return False

    def get(self, correlation_id: str) -> Optional[ChatInteraction]:
        """Recupera uma interação pelo correlation_id"""
        try:
            table = self.dynamodb.Table(self.table_name)
            response = table.get_item(Key={"correlation_id": correlation_id})
            item = response.get("Item")

            if not item:
                return None

            return ChatInteraction.from_dynamodb_item(item)

        except Exception as e:
            print(f"❌ Erro ao recuperar do DynamoDB: {e}", flush=True)
            return None

    def list_by_user(self, user_id: str, limit: int = 50) -> List[ChatInteraction]:
        """
        Lista interações de um usuário
        NOTA: Precisa de um GSI (Global Secondary Index) para consulta eficiente
        Por enquanto, fazemos scan limitado (para uso local é aceitável)
        """
        try:
            table = self.dynamodb.Table(self.table_name)

            # Scan com filtro (não é eficiente, mas funciona para dados pequenos)
            # Em produção, você criaria um GSI para user_id
            response = table.scan(
                FilterExpression="user_id = :user_id",
                ExpressionAttributeValues={":user_id": user_id},
                Limit=limit,
            )

            items = response.get("Items", [])
            # Ordena por data decrescente
            items.sort(key=lambda x: x.get("created_at", ""), reverse=True)

            return [ChatInteraction.from_dynamodb_item(item) for item in items]

        except Exception as e:
            print(f"❌ Erro ao listar por usuário: {e}", flush=True)
            return []
