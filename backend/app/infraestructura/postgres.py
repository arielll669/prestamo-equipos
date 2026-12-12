# Los contratos del dominio, ahora sobre PostgreSQL.
#
# ACID
#   Atomicidad:   todo lo que pasa en una UnidadPostgres se confirma o se deshace junto.
#   Consistencia: reglas del dominio y, además, restricciones de la base.
#   Aislamiento:  SELECT ... FOR UPDATE hace que dos peticiones hagan fila.
#   Durabilidad:  al confirmar, PostgreSQL lo escribe en disco (volumen de Docker).
from datetime import datetime

from psycopg import Connection, errors

from app.dominio.entidades import Equipo, Item, Prestamo, Usuario
from app.dominio.excepciones import EquipoDuplicado
from app.dominio.repositorios import (
    BloqueoUsuarios,
    InventarioEquipos,
    LectorEquipos,
    LectorPrestamos,
    RegistroPrestamos,
    UnidadTrabajo,
)
from app.dominio.seguridad import LectorCredenciales
from app.infraestructura.base_datos import BaseDatos

CAMPOS_EQUIPO = "id, codigo, nombre, total, disponibles"

CONSULTA_PRESTAMOS = """
    SELECT p.id, p.usuario_id, p.fecha_prestamo, p.fecha_limite, p.fecha_devolucion,
           e.codigo, d.cantidad
    FROM prestamos p
    JOIN detalle_prestamo d ON d.prestamo_id = p.id
    JOIN equipos e ON e.id = d.equipo_id
"""
# Siempre en el mismo orden, para que dos devoluciones no se bloqueen entre sí
ORDEN = " ORDER BY p.id, e.id"


def _buscar_prestamos(conn: Connection, filtro: str = "", valores: tuple = (), extra: str = "") -> list[Prestamo]:
    filas = conn.execute(CONSULTA_PRESTAMOS + filtro + ORDEN + extra, valores).fetchall()

    # Cada fila es un equipo; se agrupan por préstamo
    datos, items = {}, {}
    for *cabecera, codigo, cantidad in filas:
        datos[cabecera[0]] = cabecera
        items.setdefault(cabecera[0], []).append(Item(codigo, cantidad))

    return [
        Prestamo(numero, usuario_id, tuple(items[numero]), inicio, limite, devolucion)
        for numero, usuario_id, inicio, limite, devolucion in datos.values()
    ]


class UsuariosPostgres(BloqueoUsuarios):
    def __init__(self, conn: Connection):
        self._conn = conn

    def bloquear(self, usuario_id: int) -> Usuario | None:
        # Aislamiento: un mismo estudiante no puede pedir dos veces a la vez
        fila = self._conn.execute(
            "SELECT id, usuario, nombre, rol FROM usuarios WHERE id = %s FOR UPDATE",
            (usuario_id,),
        ).fetchone()
        return Usuario(*fila) if fila else None


class InventarioPostgres(InventarioEquipos):
    def __init__(self, conn: Connection):
        self._conn = conn

    def bloquear(self, codigos: list[str]) -> list[Equipo]:
        # Aislamiento: otra transacción espera aquí hasta que esta termine.
        # ORDER BY evita que dos pedidos se bloqueen mutuamente (deadlock).
        filas = self._conn.execute(
            f"SELECT {CAMPOS_EQUIPO} FROM equipos WHERE codigo = ANY(%s) ORDER BY id FOR UPDATE",
            (codigos,),
        ).fetchall()
        return [Equipo(*fila) for fila in filas]

    def cambiar_disponibles(self, codigo: str, diferencia: int) -> None:
        self._conn.execute(
            "UPDATE equipos SET disponibles = disponibles + %s WHERE codigo = %s",
            (diferencia, codigo),
        )

    def agregar(self, codigo: str, nombre: str, total: int) -> Equipo:
        try:
            fila = self._conn.execute(
                "INSERT INTO equipos (codigo, nombre, total, disponibles) "
                f"VALUES (%s, %s, %s, %s) RETURNING {CAMPOS_EQUIPO}",
                (codigo, nombre, total, total),
            ).fetchone()
        except errors.UniqueViolation as error:
            # El error de la base se traduce a un error del negocio
            raise EquipoDuplicado(f"Ya existe el equipo {codigo}") from error
        return Equipo(*fila)


class PrestamosPostgres(RegistroPrestamos):
    def __init__(self, conn: Connection):
        self._conn = conn

    def pendientes_de(self, usuario_id: int) -> list[Prestamo]:
        return _buscar_prestamos(
            self._conn, " WHERE p.usuario_id = %s AND p.fecha_devolucion IS NULL", (usuario_id,)
        )

    def bloquear(self, prestamo_id: int) -> Prestamo | None:
        # Aislamiento: evita que se devuelva dos veces al mismo tiempo
        encontrados = _buscar_prestamos(
            self._conn, " WHERE p.id = %s", (prestamo_id,), " FOR UPDATE OF p"
        )
        return encontrados[0] if encontrados else None

    def crear(
        self,
        usuario_id: int,
        items: tuple[Item, ...],
        fecha_prestamo: datetime,
        fecha_limite: datetime,
    ) -> Prestamo:
        prestamo_id = self._conn.execute(
            "INSERT INTO prestamos (usuario_id, fecha_prestamo, fecha_limite) "
            "VALUES (%s, %s, %s) RETURNING id",
            (usuario_id, fecha_prestamo, fecha_limite),
        ).fetchone()[0]

        for item in items:
            self._conn.execute(
                "INSERT INTO detalle_prestamo (prestamo_id, equipo_id, cantidad) "
                "SELECT %s, id, %s FROM equipos WHERE codigo = %s",
                (prestamo_id, item.cantidad, item.codigo),
            )
        return Prestamo(prestamo_id, usuario_id, items, fecha_prestamo, fecha_limite)

    def marcar_devuelto(self, prestamo_id: int, fecha: datetime) -> Prestamo:
        self._conn.execute(
            "UPDATE prestamos SET fecha_devolucion = %s WHERE id = %s", (fecha, prestamo_id)
        )
        return _buscar_prestamos(self._conn, " WHERE p.id = %s", (prestamo_id,))[0]


class UnidadPostgres(UnidadTrabajo):
    """Una transacción. Todos los repositorios usan la misma conexión."""

    def __init__(self, base_datos: BaseDatos):
        self._base_datos = base_datos

    def __enter__(self) -> "UnidadPostgres":
        self._contexto = self._base_datos.conexion()
        conn = self._contexto.__enter__()
        self.usuarios = UsuariosPostgres(conn)
        self.equipos = InventarioPostgres(conn)
        self.prestamos = PrestamosPostgres(conn)
        return self

    def __exit__(self, tipo, error, traza) -> None:
        # Atomicidad: COMMIT si todo salió bien, ROLLBACK si hubo una excepción
        self._contexto.__exit__(tipo, error, traza)


# Lecturas simples: no necesitan bloquear nada
class LectorEquiposPostgres(LectorEquipos):
    def __init__(self, base_datos: BaseDatos):
        self._base_datos = base_datos

    def listar(self) -> list[Equipo]:
        with self._base_datos.conexion() as conn:
            filas = conn.execute(f"SELECT {CAMPOS_EQUIPO} FROM equipos ORDER BY id").fetchall()
        return [Equipo(*fila) for fila in filas]


class LectorPrestamosPostgres(LectorPrestamos):
    def __init__(self, base_datos: BaseDatos):
        self._base_datos = base_datos

    def listar(self, usuario_id: int | None = None) -> list[Prestamo]:
        with self._base_datos.conexion() as conn:
            if usuario_id is None:
                return _buscar_prestamos(conn)
            return _buscar_prestamos(conn, " WHERE p.usuario_id = %s", (usuario_id,))


class CredencialesPostgres(LectorCredenciales):
    def __init__(self, base_datos: BaseDatos):
        self._base_datos = base_datos

    def buscar(self, nombre_usuario: str) -> tuple[Usuario, str] | None:
        # Los valores van aparte del SQL (%s): así no hay inyección SQL
        with self._base_datos.conexion() as conn:
            fila = conn.execute(
                "SELECT id, usuario, nombre, rol, clave_hash FROM usuarios WHERE usuario = %s",
                (nombre_usuario,),
            ).fetchone()
        return (Usuario(*fila[:4]), fila[4]) if fila else None
