from abc import ABC, abstractmethod
from typing import Any, Dict


class BaseAgent(ABC):
    """Classe base para todos os agentes"""

    def __init__(self, name: str, description: str, system_prompt: str = None):
        self.name = name
        self.description = description
        self.system_prompt = system_prompt or self._get_default_prompt()

    def _get_default_prompt(self) -> str:
        """Retorna o prompt padrão do agente (pode ser sobrescrito)"""
        return "Você é um assistente útil."

    @abstractmethod
    def process(self, message: str, user_id: str) -> Dict[str, Any]:
        """Processa a mensagem e retorna a resposta"""
        pass
