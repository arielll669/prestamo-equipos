# Contratos de autenticación.
# SOLID - I: tres contratos pequeños en lugar de uno que haga todo.
# SOLID - D: el inicio de sesión no depende de bcrypt ni de JWT, sino de estos.
from abc import ABC, abstractmethod

from app.dominio.entidades import Usuario


class LectorCredenciales(ABC):
    @abstractmethod
    def buscar(self, nombre_usuario: str) -> tuple[Usuario, str] | None:
        """Devuelve el usuario y el hash de su clave."""


class VerificadorClave(ABC):
    @abstractmethod
    def coincide(self, clave: str, clave_hash: str) -> bool: ...


class GestorTokens(ABC):
    @abstractmethod
    def crear(self, usuario: Usuario) -> str: ...

    @abstractmethod
    def leer(self, token: str) -> Usuario:
        """Lanza NoAutenticado si el token es falso o ya venció."""
