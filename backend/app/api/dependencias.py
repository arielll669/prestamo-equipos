# Lo que cada endpoint pide: los servicios y el usuario autenticado.
from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.api.contenedor import Servicios
from app.dominio.entidades import Usuario
from app.dominio.excepciones import NoAutenticado, SinPermiso

# Hace aparecer el botón "Authorize" en Swagger
esquema_token = HTTPBearer(auto_error=False, description="Pega el token que devuelve /sesion")


def obtener_servicios(request: Request) -> Servicios:
    return request.app.state.servicios


def usuario_actual(
    credenciales: HTTPAuthorizationCredentials | None = Depends(esquema_token),
    servicios: Servicios = Depends(obtener_servicios),
) -> Usuario:
    if credenciales is None:
        raise NoAutenticado("Debe iniciar sesión")
    return servicios.tokens.leer(credenciales.credentials)


def requiere_rol(rol: str):
    """Además de estar autenticado, exige un rol."""

    def revisar(usuario: Usuario = Depends(usuario_actual)) -> Usuario:
        if usuario.rol != rol:
            raise SinPermiso(f"Solo para el rol {rol}")
        return usuario

    return revisar
