from datetime import datetime
from typing import Optional
from uuid import uuid4

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from app.core.logging import logger
from app.schemas.chat import ChatRequest, ChatResponse, ChatStatusResponse
from app.services.sqs_service import send_message
from shared.dynamodb_client import DynamoDBClient
from shared.models.chat_history import ChatInteraction, ChatStatus

router = APIRouter()
dynamodb = DynamoDBClient()


# Modelo para feedback (pode ficar aqui ou no schemas/chat.py)
class FeedbackRequest(BaseModel):
    rating: int = Field(..., ge=1, le=5, description="Avaliação de 1 a 5 estrelas")
    comment: Optional[str] = Field(
        None, max_length=500, description="Comentário opcional"
    )


@router.post("/chat", response_model=ChatResponse, status_code=status.HTTP_202_ACCEPTED)
def chat(request: ChatRequest):
    """Endpoint assíncrono - retorna correlation_id imediatamente"""

    correlation_id = str(uuid4())

    # 1. Salva a interação como PROCESSING no DynamoDB
    interaction = ChatInteraction(
        correlation_id=correlation_id,
        user_id=request.user_id,
        user_message=request.message,
        status=ChatStatus.PROCESSING,
        created_at=datetime.now(),
        updated_at=datetime.now(),
    )

    if not dynamodb.save(interaction):
        logger.error("failed_to_save_to_dynamodb", correlation_id=correlation_id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro ao salvar requisição",
        )

    # 2. Envia para a fila SQS
    payload = {
        "correlation_id": correlation_id,
        "user_id": request.user_id,
        "message": request.message,
    }

    send_message(payload)

    logger.info(
        "message_sent_to_queue",
        correlation_id=correlation_id,
        user_id=request.user_id,
    )

    return ChatResponse(
        status="processing",
        correlation_id=correlation_id,
    )


@router.get("/chat/{correlation_id}", response_model=ChatStatusResponse)
def get_chat_status(correlation_id: str):
    """Consulta o status e resposta de uma requisição"""

    interaction = dynamodb.get(correlation_id)

    if not interaction:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Requisição {correlation_id} não encontrada",
        )

    # Usa o from_interaction para converter
    return ChatStatusResponse.from_interaction(interaction)


@router.get("/chat/history/{user_id}")
def get_user_history(user_id: str, limit: int = 20):
    """Lista histórico de conversas do usuário"""

    interactions = dynamodb.list_by_user(user_id, limit)

    return {
        "user_id": user_id,
        "total": len(interactions),
        "conversations": [
            {
                "correlation_id": item.correlation_id,
                "user_message": item.user_message[:100],  # Preview
                "status": item.status,
                "agent_type": item.agent_type,
                "created_at": item.created_at.isoformat(),
                "response_preview": (
                    item.response[:100]
                    if isinstance(item.response, str)
                    else (
                        item.response.get("response", "")[:100]
                        if item.response
                        else None
                    )
                ),
                "rating": item.rating,  # Se tiver feedback
            }
            for item in interactions
        ],
    }


@router.post("/chat/{correlation_id}/feedback")
def add_feedback(correlation_id: str, feedback: FeedbackRequest):
    """Usuário avalia a resposta (1-5 estrelas)"""

    # 1. Busca a interação
    interaction = dynamodb.get(correlation_id)

    if not interaction:
        raise HTTPException(
            status_code=404, detail=f"Interação {correlation_id} não encontrada"
        )

    # 2. Verifica se já foi respondida
    if interaction.status != ChatStatus.COMPLETED:
        raise HTTPException(
            status_code=400,
            detail=f"Não é possível avaliar uma interação em status {interaction.status}",
        )

    # 3. Adiciona o feedback
    interaction.rating = feedback.rating
    interaction.feedback_comment = feedback.comment
    interaction.feedback_created_at = datetime.now()
    interaction.updated_at = datetime.now()

    # 4. Salva no DynamoDB
    if not dynamodb.save(interaction):
        raise HTTPException(status_code=500, detail="Erro ao salvar feedback")

    logger.info(
        "feedback_received",
        correlation_id=correlation_id,
        rating=feedback.rating,
        user_id=interaction.user_id,
    )

    return {
        "status": "feedback_received",
        "correlation_id": correlation_id,
        "rating": feedback.rating,
        "message": "Obrigado pelo seu feedback!",
    }


@router.get("/chat/{correlation_id}/feedback")
def get_feedback(correlation_id: str):
    """Consulta o feedback de uma interação"""

    interaction = dynamodb.get(correlation_id)

    if not interaction:
        raise HTTPException(status_code=404, detail="Interação não encontrada")

    return {
        "correlation_id": correlation_id,
        "has_feedback": interaction.rating is not None,
        "rating": interaction.rating,
        "comment": interaction.feedback_comment,
        "feedback_created_at": interaction.feedback_created_at,
    }
