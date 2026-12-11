from fastapi import APIRouter

from app.core.config import get_settings

router = APIRouter(tags=["health"])


@router.get("/health")
def health() -> dict[str, str]:
    """Indica se a API está a funcionar."""
    return {"status": "ok", "version": get_settings().version}
