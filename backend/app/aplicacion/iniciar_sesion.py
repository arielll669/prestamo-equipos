# Caso de uso: comprobar usuario y clave y entregar un token.
from app.dominio.entidades import Usuario
from app.dominio.excepciones import NoAutenticado
from app.dominio.seguridad import GestorTokens, LectorCredenciales, VerificadorClave


class IniciarSesion:
    def __init__(
        self,
        credenciales: LectorCredenciales,
        verificador: VerificadorClave,
        tokens: GestorTokens,
    ):
        self._credenciales = credenciales
        self._verificador = verificador
        self._tokens = tokens

    def ejecutar(self, nombre_usuario: str, clave: str) -> tuple[Usuario, str]:
        encontrado = self._credenciales.buscar(nombre_usuario)

        # Mismo mensaje en ambos casos: no se revela qué usuarios existen
        if encontrado is None or not self._verificador.coincide(clave, encontrado[1]):
            raise NoAutenticado("Usuario o clave incorrectos")

        usuario = encontrado[0]
        return usuario, self._tokens.crear(usuario)
