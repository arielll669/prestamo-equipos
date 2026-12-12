# Manejo de excepciones en un solo lugar: los endpoints no tienen try/except.
# Todas las respuestas de error tienen la misma forma: {"error", "mensaje"}.
#
# SOLID - S: aquí solo se convierten errores en respuestas HTTP.
# SOLID - O: un error nuevo que herede de un grupo ya tiene código sin tocar nada.
import logging

import psycopg
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.dominio import excepciones as ex

registro = logging.getLogger("prestamos")

CODIGOS = {
    ex.SolicitudInvalida: 400,
    ex.NoAutenticado: 401,
    ex.SinPermiso: 403,
    ex.NoEncontrado: 404,
    ex.Conflicto: 409,
}


def responder(codigo: int, error: str, mensaje: str) -> JSONResponse:
    cabeceras = {"WWW-Authenticate": "Bearer"} if codigo == 401 else None
    return JSONResponse({"error": error, "mensaje": mensaje}, codigo, cabeceras)


def registrar_errores(app: FastAPI) -> None:
    @app.exception_handler(ex.ErrorDominio)
    def del_negocio(request: Request, error: ex.ErrorDominio):
        # Se busca el código en la clase del error o en la de sus padres
        codigo = next((CODIGOS[c] for c in type(error).__mro__ if c in CODIGOS), 400)
        registro.warning("%s %s: %s", request.method, request.url.path, error)
        return responder(codigo, type(error).__name__, str(error))

    @app.exception_handler(RequestValidationError)
    def datos_invalidos(request: Request, error: RequestValidationError):
        campos = ", ".join(".".join(str(x) for x in e["loc"][1:]) or "cuerpo" for e in error.errors())
        registro.warning("%s %s: datos inválidos en %s", request.method, request.url.path, campos)
        return responder(422, "DatosInvalidos", f"Revise: {campos}")

    @app.exception_handler(psycopg.DataError)
    def dato_no_admitido(request: Request, error: psycopg.DataError):
        registro.warning("La base rechazó un dato: %s", error)
        return responder(400, "SolicitudInvalida", "Hay un dato con formato no admitido")

    @app.exception_handler(psycopg.OperationalError)
    def sin_base(request: Request, error: psycopg.OperationalError):
        # Base apagada, sin conexiones libres, etc. Se puede reintentar.
        registro.error("Base de datos no disponible: %s", error)
        return responder(503, "ServicioNoDisponible", "Inténtelo de nuevo en unos segundos")

    @app.exception_handler(Exception)
    def inesperado(request: Request, error: Exception):
        # El detalle queda en los logs; al usuario no se le muestra
        registro.error("Error no controlado", exc_info=error)
        return responder(500, "ErrorInterno", "Ocurrió un error inesperado")
