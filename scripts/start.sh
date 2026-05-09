#!/usr/bin/env bash
set -e

echo "╔══════════════════════════════════════════════╗"
echo "║         SWARM TERMINAL - Starting...          ║"
echo "╚══════════════════════════════════════════════╝"

# Check .env exists
if [ ! -f .env ]; then
  echo "⚠  .env not found. Copying from .env.example..."
  cp .env.example .env
  echo "✓  .env created. Edit it with your API keys!"
fi

# Pull and build
docker compose pull --ignore-buildable
docker compose build

# Start infrastructure first
echo ""
echo "▶ Starting PostgreSQL + Redis..."
docker compose up -d postgres redis

# Wait for healthy state
echo "⏳ Waiting for database..."
until docker compose exec postgres pg_isready -U swarm -d swarm_terminal > /dev/null 2>&1; do
  sleep 1
done
echo "✓  PostgreSQL ready"

until docker compose exec redis redis-cli -a "${REDIS_PASSWORD:-redispassword}" ping > /dev/null 2>&1; do
  sleep 1
done
echo "✓  Redis ready"

# Start all services
echo ""
echo "▶ Starting all services..."
docker compose up -d

echo ""
echo "╔══════════════════════════════════════════════╗"
echo "║  SWARM TERMINAL is running!                   ║"
echo "║                                               ║"
echo "║  Dashboard:  http://localhost:3000            ║"
echo "║  API:        http://localhost:8000/api/docs   ║"
echo "╚══════════════════════════════════════════════╝"
