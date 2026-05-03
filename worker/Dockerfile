# worker/Dockerfile
FROM python:3.11-slim

WORKDIR /app

# Instalar dependências
COPY worker/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copiar código do worker
COPY worker/app ./app

# Copiar shared
COPY shared ./shared

# PYTHONPATH
#ENV PYTHONPATH=/app:/app/shared

ENV PYTHONPATH=/app

# Usuário não-root
RUN useradd -m -u 1000 appuser && chown -R appuser:appuser /app
USER appuser

CMD ["python", "-m", "app.consumer"]