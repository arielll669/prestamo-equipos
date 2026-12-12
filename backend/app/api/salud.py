from fastapi import APIRouter, Request, Response
from opentelemetry.instrumentation.utils import suppress_instrumentation

router = APIRouter(tags=["sistema"])


# Sirve para saber si la API y la base están funcionando
@router.get("/salud")
def salud(request: Request, response: Response):
    # Sin trazas: Docker llama a esta ruta cada pocos segundos
    with suppress_instrumentation():
        hay_base = request.app.state.base_datos.responde()

    if hay_base:
        return {"api": "ok", "base_datos": "ok"}

    response.status_code = 503  # servicio no disponible
    return {"api": "ok", "base_datos": "sin conexion"}
