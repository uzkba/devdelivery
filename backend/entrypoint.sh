#!/bin/sh
set -e

echo "Executando migrations do Alembic..."
alembic upgrade head

echo "Iniciando FastAPI..."
exec uvicorn main:app --host 0.0.0.0 --port "${PORT:-8000}"