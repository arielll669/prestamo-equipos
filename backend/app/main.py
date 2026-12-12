# Punto de arranque: arma la aplicación y conecta las piezas.
# SOLID - S: aquí no hay reglas de negocio ni SQL, solo el armado.
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api import rutas, salud
from app.api.contenedor import crear_servicios
from app.api.errores import registrar_errores
from app.config import cargar_config
from app.infraestructura.base_datos import BaseDatos
from app.infraestructura.telemetria import configurar_telemetria


@asynccontextmanager
async def ciclo_de_vida(app: FastAPI):
    # Al encender se abre la base y al apagar se cierra
    config = cargar_config()
    base_datos = BaseDatos(config.database_url)
    base_datos.abrir()
    app.state.base_datos = base_datos
    app.state.servicios = crear_servicios(config, base_datos)
    yield
    base_datos.cerrar()


def crear_app() -> FastAPI:
    app = FastAPI(title="Préstamo de equipos de laboratorio", lifespan=ciclo_de_vida)
    app.include_router(rutas.router)
    app.include_router(salud.router)
    registrar_errores(app)
    configurar_telemetria(app)
    return app


app = crear_app()
