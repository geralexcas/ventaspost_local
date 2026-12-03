"""
Aplicación principal de FastAPI para VentasPOS.
Constitución: Punto 5 - Lógica fuera de la interfaz.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.app.db import engine, Base, inicializar_bd
from backend.app.models import Role, User, SessionToken
from backend.app.routes import auth, users, articles, movements, proveedores, clientes, serial_numbers, company_settings, sales

app = FastAPI(
    title="VentasPOS API",
    description="API para el sistema VentasPOS Local",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Configurar CORS para desarrollo
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost", "http://localhost:*", "http://127.0.0.1", "http://127.0.0.1:*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Incluir routers
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(articles.router)
app.include_router(movements.router)
app.include_router(proveedores.router)
app.include_router(clientes.router)
app.include_router(serial_numbers.router)
app.include_router(company_settings.router)
app.include_router(sales.router)


# Evento startup: inicializar base de datos
@app.on_event("startup")
def startup_event():
    """Inicializar BD al arrancar la aplicación."""
    # Verificar si estamos en modo test
    import os
    if os.getenv("TESTING") != "True":
        inicializar_bd()
        print("✓ Base de datos inicializada")


@app.get("/api/v1/health")
async def health_check():
    """Endpoint de health check."""
    return {"status": "ok", "version": "1.0.0"}
