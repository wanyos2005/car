#!/bin/sh
set -e

echo "Running Alembic migrations..."
alembic upgrade head

echo "Starting Vehicle Service..."
exec uvicorn main:app --host 0.0.0.0 --port 8002
