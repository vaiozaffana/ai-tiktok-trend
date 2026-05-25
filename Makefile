dev:
	uv run uvicorn app.main:app --reload

init-db:
	uv run alembic revision --autogenerate -m "Initial migration"

migrate:
	uv run alembic upgrade head

worker:
	uv run celery -A app.worker worker --loglevel=info

flowers:
	uv run celery -A app.worker flower --port=5555