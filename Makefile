# Atalhos para o dia a dia. Usa: make <comando>

.PHONY: setup api demo web test lint format migrate docker

setup:  ## Instala tudo (backend e frontend)
	cd backend && python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
	cd backend && .venv/bin/alembic upgrade head
	cd frontend && npm install

api:  ## Arranca a API em http://localhost:8000
	cd backend && .venv/bin/uvicorn app.main:app --reload

demo:  ## Arranca a API com dados de demonstração (sem internet)
	cd backend && CIPRI_VULN_SOURCE=demo .venv/bin/uvicorn app.main:app --reload

web:  ## Arranca o frontend em http://localhost:5173
	cd frontend && npm run dev

test:  ## Corre todos os testes do backend
	cd backend && .venv/bin/pytest

lint:  ## Verifica estilo e erros comuns
	cd backend && .venv/bin/ruff check . && .venv/bin/ruff format --check .
	cd frontend && npm run lint

format:  ## Formata o código Python
	cd backend && .venv/bin/ruff format . && .venv/bin/ruff check --fix .

migrate:  ## Gera uma migração nova depois de mudares os modelos (make migrate m="descricao")
	cd backend && .venv/bin/alembic revision --autogenerate -m "$(m)" && .venv/bin/alembic upgrade head

docker:  ## Arranca tudo com Docker e PostgreSQL
	docker compose up --build
