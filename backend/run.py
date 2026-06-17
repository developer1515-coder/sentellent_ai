"""
Local development entry point.
Run with: python run.py
Or via uvicorn: uvicorn app.main:app --reload --port 8000
"""
import uvicorn
from app.config import settings

if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level="debug" if settings.DEBUG else "info",
    )
