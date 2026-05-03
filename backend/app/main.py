# backend/app/main.py
from contextlib import asynccontextmanager

from fastapi import BackgroundTasks, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from shared.config import settings
from shared.sqs_client import get_sqs_client

sqs = get_sqs_client()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: verifica conexão com SQS
    print("🚀 Starting backend...")
    yield
    # Shutdown: fecha conexões
    print("👋 Shutting down...")


app = FastAPI(title="Agentic Support System API", version="1.0.0", lifespan=lifespan)

# CORS para frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health():
    return {"status": "ok"}


# Importar routers depois do app criado
from app.api.v1.endpoints import chat

app.include_router(chat.router, prefix="/api/v1")
