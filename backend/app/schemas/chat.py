from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class ChatRequest(BaseModel):
    """Request para enviar mensagem"""

    user_id: str
    message: str


class ChatResponse(BaseModel):
    """Response imediato (assíncrono)"""

    status: str
    correlation_id: str


# 🔥 ChatStatusResponse agora vem do shared, não precisa definir aqui
# Mas se quiser manter para compatibilidade, pode fazer assim:
from shared.models.chat_history import ChatInteraction


class ChatStatusResponse(BaseModel):
    """Resposta completa para GET /chat/{correlation_id}"""

    correlation_id: str
    status: str
    response: Optional[str] = None
    error_message: Optional[str] = None
    agent_type: Optional[str] = None
    model_used: Optional[str] = None
    processing_time_ms: Optional[int] = None
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_interaction(cls, interaction: ChatInteraction):
        """Converte do modelo shared para response"""
        return cls(
            correlation_id=interaction.correlation_id,
            status=interaction.status,
            response=(
                interaction.response
                if isinstance(interaction.response, str)
                else (
                    interaction.response.get("response")
                    if interaction.response
                    else None
                )
            ),
            error_message=interaction.error_message,
            agent_type=interaction.agent_type,
            model_used=interaction.model_used,
            processing_time_ms=interaction.processing_time_ms,
            created_at=interaction.created_at,
            updated_at=interaction.updated_at,
        )
