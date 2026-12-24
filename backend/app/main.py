
from fastapi import FastAPI
from sqlalchemy import text

from app.config import settings
from app.database import engine
from app.api.auth import router as auth_router
from app.api.companies import router as companies_router
from app.api.invoices import router as invoices_router

app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
)
app.include_router(invoices_router)
app.include_router(auth_router)
app.include_router(companies_router)


@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "application": settings.app_name,
    }


@app.get("/health/db")
async def database_health_check():
    async with engine.connect() as connection:
        await connection.execute(text("SELECT 1"))

    return {
        "status": "healthy",
        "database": "connected",
    }
