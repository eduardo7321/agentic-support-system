import os

from openai import OpenAI


def get_openai_client():
    """Retorna o cliente OpenAI configurado"""
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise ValueError("OPENAI_API_KEY não encontrada nas variáveis de ambiente")

    return OpenAI(api_key=api_key)
