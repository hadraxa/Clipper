from fastapi import APIRouter

from app.config import settings

router = APIRouter()


@router.get("/health", tags=["system"])
def health_check() -> dict[str, str]:
    """Liveness probe used by the frontend and by local dev tooling."""
    return {"status": "ok", "app": settings.app_name, "version": settings.app_version}


@router.get("/hello", tags=["system"])
def hello(name: str = "world") -> dict[str, str]:
    """Example endpoint wiring the Next.js frontend to the Python backend."""
    return {"message": f"Hello, {name}!"}