from datetime import datetime
from enum import Enum
from typing import Any, Dict, Optional, Union

from pydantic import BaseModel, Field


class ChatStatus(str, Enum):
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class ChatInteraction(BaseModel):
    """Modelo completo de uma interação"""

    correlation_id: str
    user_id: str
    user_message: str
    status: ChatStatus
    agent_type: Optional[str] = None
    response: Optional[Union[str, Dict[str, Any]]] = None
    error_message: Optional[str] = None
    model_used: Optional[str] = None
    tokens_used: Optional[int] = None
    processing_time_ms: Optional[int] = None
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)

    # 🔥 Campos de feedback
    rating: Optional[int] = None  # 1-5 estrelas
    feedback_comment: Optional[str] = None
    feedback_created_at: Optional[datetime] = None

    class Config:
        use_enum_values = True
        json_encoders = {datetime: lambda v: v.isoformat()}

    def to_dynamodb_item(self) -> dict:
        """Converte para formato DynamoDB"""

        # Extrai a resposta como string se for dict
        response_value = None
        if self.response:
            if isinstance(self.response, dict):
                response_value = self.response.get("response", str(self.response))
            else:
                response_value = self.response

        item = {
            "correlation_id": self.correlation_id,
            "user_id": self.user_id,
            "user_message": self.user_message,
            "status": self.status,
            "agent_type": self.agent_type,
            "response": response_value,
            "error_message": self.error_message,
            "model_used": self.model_used,
            "tokens_used": self.tokens_used,
            "processing_time_ms": self.processing_time_ms,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "ttl": int(self.created_at.timestamp()) + 30 * 24 * 3600,
            # Feedback
            "rating": self.rating,
            "feedback_comment": self.feedback_comment,
            "feedback_created_at": (
                self.feedback_created_at.isoformat()
                if self.feedback_created_at
                else None
            ),
        }

        # Remove valores None
        return {k: v for k, v in item.items() if v is not None}

    @classmethod
    def from_dynamodb_item(cls, item: dict) -> "ChatInteraction":
        """Cria modelo a partir do DynamoDB"""
        return cls(
            correlation_id=item["correlation_id"],
            user_id=item["user_id"],
            user_message=item["user_message"],
            status=item["status"],
            agent_type=item.get("agent_type"),
            response=item.get("response"),
            error_message=item.get("error_message"),
            model_used=item.get("model_used"),
            tokens_used=item.get("tokens_used"),
            processing_time_ms=item.get("processing_time_ms"),
            created_at=datetime.fromisoformat(item["created_at"]),
            updated_at=datetime.fromisoformat(item["updated_at"]),
            # Feedback
            rating=item.get("rating"),
            feedback_comment=item.get("feedback_comment"),
            feedback_created_at=(
                datetime.fromisoformat(item["feedback_created_at"])
                if item.get("feedback_created_at")
                else None
            ),
        )
