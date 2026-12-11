FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

# Correr como utilizador sem privilégios (boa prática de segurança).
RUN useradd --create-home appuser && chown -R appuser /app
USER appuser

EXPOSE 8000

# Aplica as migrações e arranca a API.
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
