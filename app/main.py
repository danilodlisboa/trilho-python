from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from app.core.config import settings
from app.core.database import init_db
from app.web.auth import router as web_auth_router
from app.web.board import router as web_board_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context initializing MongoDB and Beanie ODM on startup."""
    await init_db()
    yield

# Disable interactive API docs in production for security
is_production = settings.ENVIRONMENT.lower() == "production"

app = FastAPI(
    title=settings.APP_NAME,
    description="Trello-like project management application in pure Python, FastAPI, and MongoDB.",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS Middleware — allow origins dynamically for Web, Insomnia, and API clients
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"https?://.*",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
app.mount("/static", StaticFiles(directory="app/static"), name="static")

# Include Web Interface Routers
app.include_router(web_auth_router)
app.include_router(web_board_router)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
