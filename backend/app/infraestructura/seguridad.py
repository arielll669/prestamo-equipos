# bcrypt para las claves y JWT para los tokens.
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from app.dominio.entidades import Usuario
from app.dominio.excepciones import NoAutenticado
from app.dominio.seguridad import GestorTokens, VerificadorClave


class VerificadorBcrypt(VerificadorClave):
    def coincide(self, clave: str, clave_hash: str) -> bool:
        datos = clave.encode()
        # bcrypt no admite más de 72 bytes
        return len(datos) <= 72 and bcrypt.checkpw(datos, clave_hash.encode())


class TokensJwt(GestorTokens):
    """El token va firmado: si alguien lo cambia, la firma ya no coincide."""

    def __init__(self, secreto: str, minutos: int):
        self._secreto = secreto
        self._duracion = timedelta(minutes=minutos)

    def crear(self, usuario: Usuario) -> str:
        datos = {
            "sub": str(usuario.id),
            "usuario": usuario.usuario,
            "nombre": usuario.nombre,
            "rol": usuario.rol,
            "exp": datetime.now(timezone.utc) + self._duracion,
        }
        return jwt.encode(datos, self._secreto, algorithm="HS256")

    def leer(self, token: str) -> Usuario:
        try:
            datos = jwt.decode(
                token,
                self._secreto,
                algorithms=["HS256"],
                options={"require": ["exp", "sub"]},
            )
        except jwt.InvalidTokenError as error:
            raise NoAutenticado("Token inválido o vencido") from error
        return Usuario(int(datos["sub"]), datos["usuario"], datos["nombre"], datos["rol"])
