from uuid import uuid4

from fastapi import APIRouter, status

from app.core.logging import logger
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.sqs_service import send_message

router = APIRouter()


@router.post("/chat", response_model=ChatResponse, status_code=status.HTTP_202_ACCEPTED)
def chat(request: ChatRequest):
    correlation_id = str(uuid4())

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
