from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.database import engine
from app.routers import clientes, relatorios, reservas, salas, unidades


app = FastAPI(
    title="WorkHub API",
    description="API de reservas de salas de coworking. Documentação interativa em /docs.",
    version="2.0.0",
)

app.include_router(unidades.router)
app.include_router(salas.router)
app.include_router(clientes.router)
app.include_router(reservas.router)
app.include_router(relatorios.router)


@app.get("/health", tags=["Sistema"])
async def health():
    try:
        async with engine.connect() as connection:
            await connection.execute(text("SELECT 1"))
        return {"status": "ok", "database": "connected"}
    except Exception as exc:
        raise HTTPException(503, "Banco de dados indisponível") from exc


@app.exception_handler(IntegrityError)
async def integrity_error_handler(request, exc: IntegrityError):
    return JSONResponse(
        status_code=409,
        content={"detail": "Conflito de integridade: valor duplicado ou registro relacionado"},
    )
