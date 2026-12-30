# Stage 1: Build React + Vite frontend
FROM node:20-alpine AS frontend-builder

WORKDIR /frontend
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# Stage 2: FastAPI backend + built SPA static assets
FROM python:3.12-slim

RUN useradd -m -u 1000 user

WORKDIR /app

# Install system dependencies for psycopg2 and other packages
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY backend ./backend
COPY alembic ./alembic
COPY alembic.ini start.sh ./
COPY --from=frontend-builder /frontend/dist ./frontend/dist

RUN chmod +x start.sh && mkdir -p /app/data && chown -R 1000:1000 /app

USER 1000

ENV PYTHONPATH=/app
ENV PYTHONUNBUFFERED=1
ENV PORT=7860
ENV DATABASE_URL=sqlite:////app/data/sql_app.db

EXPOSE 7860

CMD ["/bin/sh", "start.sh"]
