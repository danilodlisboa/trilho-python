from fastapi import APIRouter, HTTPException, status
from app.core.config import settings

router = APIRouter(prefix="/seed", tags=["Database Seed"])

@router.post("/", status_code=200)
async def seed_database():
    """Seeds MongoDB with test user and demo boards (Strictly disabled in production)."""
    if settings.ENVIRONMENT.lower() == "production" or not settings.ENABLE_SEED_ENDPOINT:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Database seed endpoint is disabled in production environment"
        )
    
    try:
        from tools.seed import run_seed
        result = await run_seed()
        return result
    except ImportError:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Tools package is not available in remote container environment"
        )
