from typing import Any, Dict

from ..llm.client import get_openai_client
from .base import BaseAgent


class FAQAgent(BaseAgent):
    """Agente para responder perguntas gerais e FAQ"""

    def __init__(self):
        super().__init__(
            name="FAQ Agent",
            description="Responde perguntas gerais, FAQs e informações sobre o sistema",
        )

    def _get_default_prompt(self) -> str:
        return """Você é um assistente de atendimento ao cliente, especialista em responder perguntas gerais sobre a empresa, como horário de funcionamento, localização, políticas e serviços.

Regras:
1. Seja amigável e prestativo
2. Responda de forma clara e objetiva
3. Se não souber a resposta, sugira que o usuário fale com um atendente
4. Mantenha o tom profissional mas acolhedor"""

    def process(self, message: str, user_id: str) -> Dict[str, Any]:
        try:
            client = get_openai_client()

            response = client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": self.system_prompt},
                    {"role": "user", "content": message},
                ],
                temperature=0.7,
                max_tokens=500,
            )

            resposta = response.choices[0].message.content

            return {
                "agent": self.name,
                "response": resposta,
                "user_id": user_id,
                "source": "faq",
                "model": "openai",
            }
        except Exception as e:
            return {
                "agent": self.name,
                "response": f"⚠️ Erro ao processar sua pergunta: {str(e)}",
                "user_id": user_id,
                "source": "faq",
                "error": True,
            }
