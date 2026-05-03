# Agentic Support System

Sistema de atendimento inteligente baseado em arquitetura multiagente, com orquestração via LangGraph, processamento assíncrono com SQS e integração com modelos da OpenAI, focado em escalabilidade, desacoplamento e roteamento inteligente de requisições.

## Objetivo

Construir uma arquitetura escalável de agentes de IA onde:
- Um **backend (FastAPI)** recebe requisições e as envia para uma **fila SQS**
- Um **worker** consome as mensagens e usa **LangGraph** para rotear para o agente especializado correto
- Cada agente (FAQ, Tech, etc.) processa a mensagem com **OpenAI** e retorna respostas inteligentes

## Arquitetura

```mermaid
graph TD

    User((Usuário)) --> Client[Client]
    Client --> BE[Backend FastAPI]

    subgraph "Camada de Mensageria"
        BE --> SQS[(ElasticMQ SQS)]
        SQS -.-> DLQ[DLQ: agent-queue-dlq]
    end

    SQS --> Worker[Worker]

    subgraph "Orquestração LangGraph"
        Worker --> Router{Roteador}
        Router --> FAQ[FAQ Agent]
        Router --> Tech[Tech Agent]
        Router --> Others[Outros Agentes]
    end

    FAQ --> LLM[OpenAI GPT-3.5/4]
    Tech --> LLM
    Others --> LLM

    %% Estilos de Cores
    classDef main fill:#e1f5fe,stroke:#01579b,stroke-width:2px;
    classDef agent fill:#f3e5f5,stroke:#4a148c,stroke-width:1px;
    classDef cloud fill:#fff3e0,stroke:#e65100,stroke-width:1px;

    class BE,Worker main;
    class FAQ,Tech,Others agent;
    class LLM cloud;
```

## Tecnologias Utilizadas

| Camada | Tecnologias |
|--------|-------------|
| **Backend API** | FastAPI, Uvicorn, Pydantic |
| **Mensageria** | ElasticMQ (SQS-compatible) |
| **Orquestração** | LangGraph, LangChain |
| **IA/LLM** | OpenAI API (GPT-3.5/4) |
| **Containerização** | Docker, Docker Compose |
| **Armazenamento** | DynamoDB Local (memória), ChromaDB (RAG) |

## Como Executar

### Pré-requisitos

- Docker e Docker Compose
- Python 3.11+
- Chave de API da OpenAI

### Passo a Passo

1. **Clone o repositório**
```bash
git clone https://github.com/eduardo7321/agentic-support-system.git
cd agentic-support-system
```

2. **Configure as variáveis de ambiente**

Crie um arquivo .env na raiz do projeto:

3. **Execute o sistema**

```bash
docker-compose up --build
```

4. **Teste o sistema**

Em outro terminal:

```bash
# Pergunta geral (FAQ)
curl -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{"user_id": "123", "message": "Qual o horário de funcionamento?"}'
```

```bash
# Problema técnico (Tech)
curl -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{"user_id": "456", "message": "Erro 500 na API"}'
```

## Estrutura do Projeto

```bash
agentic-support-system/
├── backend/
│   └── app/
│       ├── api/v1/endpoints/chat.py   # Endpoint /chat
│       ├── core/logging.py            # Configuração de logs
│       ├── schemas/chat.py            # Schemas Pydantic
│       └── services/sqs_service.py    # Envio para SQS
├── worker/
│   └── app/
│       ├── agents/
│       │   ├── base.py                # Classe base dos agentes
│       │   ├── faq_agent.py           # Agente FAQ
│       │   └── tech_agent.py          # Agente Tech
│       ├── graph/
│       │   └── router.py              # LangGraph router
│       ├── llm/client.py              # Cliente OpenAI
│       └── consumer.py                # Worker consumer
├── shared/
│   ├── config.py                      # Configurações compartilhadas
│   └── sqs_client.py                  # Cliente SQS
├── docker-compose.yml
└── README.md
```


## Fluxo de uma Requisição

Usuário envia mensagem via POST /chat

Backend gera correlation_id e envia para fila SQS

Worker consome a mensagem

LangGraph classifica a intenção (FAQ ou Tech)

Agente especializado chama OpenAI

Resposta é processada (callback futuramente)

## Exemplos de Respostas
FAQ Agent

```bash
json
{
  "agent": "FAQ Agent",
  "response": "Olá! O horário de funcionamento do nosso suporte é de segunda a sexta-feira, das 9h às 18h. Como posso ajudar?",
  "model": "openai"
}
```

Tech Agent
```bash
json
{
  "agent": "Tech Agent",
  "response": "Um erro 500 indica um problema interno no servidor. Aqui estão algumas etapas para diagnosticar...",
  "model": "openai"
}
```

## Licença
MIT

## Autor
Eduardo Silva [GitHub](https://github.com/eduardo7321)