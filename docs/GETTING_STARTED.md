# GETTING_STARTED.md - Developer Guide

This guide walks you through setting up and running **Trilho** on your local system.

## 1. Prerequisites
- Python 3.12+ / 3.14
- `uv` package manager (`pip install uv`)
- MongoDB Server running on `localhost:27017` (or Docker `docker run -d -p 27017:27017 mongo:latest`)

## 2. Step-by-Step Installation

```bash
# 1. Sync dependencies with uv
uv sync

# 2. Copy environment configuration
cp .env.example .env

# 3. Clean or Seed MongoDB database with test data
uv run python -m tools.clean
uv run python -m tools.seed

# 4. Start the application dev server
uv run uvicorn app.main:app --reload --port 8000
```

## 3. URLs
- **Web App:** `http://127.0.0.1:8000`
- **Swagger REST API Docs:** `http://127.0.0.1:8000/docs`
- **ReDoc API Docs:** `http://127.0.0.1:8000/redoc`

## 4. Test Credentials
- **Email:** `admin@trilho.com`
- **Password:** `password123`
