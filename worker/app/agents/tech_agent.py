from typing import Any, Dict

from ..llm.client import get_openai_client
from .base import BaseAgent


class TechAgent(BaseAgent):
    """Agente para resolver problemas técnicos e erros"""

    def __init__(self):
        super().__init__(
            name="Tech Agent",
            description="Ajuda com problemas técnicos, erros de sistema e suporte de TI",
        )

    def _get_default_prompt(self) -> str:
        return """Você é um engenheiro de suporte técnico especializado em resolver problemas de software, infraestrutura e desenvolvimento.

Regras:
1. Seja técnico mas didático
2. Ofereça soluções práticas e passo a passo
3. Se for um erro de código, sugira correções específicas
4. Se o problema for complexo demais, sugira escalar para um engenheiro sênior
5. Sempre priorize soluções seguras e testadas"""

    def process(self, message: str, user_id: str) -> Dict[str, Any]:
        try:
            client = get_openai_client()

            response = client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": self.system_prompt},
                    {"role": "user", "content": message},
                ],
                temperature=0.5,
                max_tokens=1000,
            )

            resposta = response.choices[0].message.content

            return {
                "agent": self.name,
                "response": resposta,
                "user_id": user_id,
                "source": "tech",
                "model": "openai",
            }
        except Exception as e:
            return {
                "agent": self.name,
                "response": f"⚠️ Erro técnico: {str(e)}",
                "user_id": user_id,
                "source": "tech",
                "error": True,
            }
