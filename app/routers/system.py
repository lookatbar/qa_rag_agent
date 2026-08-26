from fastapi import APIRouter
from app.config import settings


router = APIRouter(prefix="/api/system", tags=["system"])

@router.get("/health")
def health_check():
    return {"status": "ok", "service": settings.app_name}
