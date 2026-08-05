from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from app.api.v1.auth import router as api_auth_router
from app.api.v1.boards import router as api_boards_router
from app.api.v1.cards import router as api_cards_router
from app.api.v1.columns import router as api_columns_router
from app.api.v1.custom_fields import router as api_custom_fields_router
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

# CORS Middleware — restrict origins in production
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if not is_production else [],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["*"],
)

# Mount static files
app.mount("/static", StaticFiles(directory="app/static"), name="static")

# Include Decoupled REST API Routers
app.include_router(api_auth_router, prefix="/api/v1")
app.include_router(api_boards_router, prefix="/api/v1")
app.include_router(api_columns_router, prefix="/api/v1")
app.include_router(api_cards_router, prefix="/api/v1")
app.include_router(api_custom_fields_router, prefix="/api/v1")

# Conditionally include seed router only in non-production environments
if not is_production:
    from app.api.v1.seed import router as api_seed_router
    app.include_router(api_seed_router, prefix="/api/v1")

# Include Web Interface Routers
app.include_router(web_auth_router)
app.include_router(web_board_router)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
