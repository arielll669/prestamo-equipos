# SOLID - S: solo maneja las conexiones con PostgreSQL.
#
# Patrón Object Pool: se abren unas pocas conexiones y se reutilizan,
# porque abrir una nueva en cada petición es lento.
import psycopg
from psycopg_pool import ConnectionPool


class BaseDatos:
    def __init__(self, url: str):
        self._pool = ConnectionPool(
            url,
            min_size=1,
            max_size=10,
            open=False,
            # Si la base no responde, se avisa rápido en vez de colgar la petición
            timeout=5,
            # Descarta conexiones muertas, por ejemplo si la base se reinició
            check=ConnectionPool.check_connection,
        )

    def abrir(self) -> None:
        self._pool.open(wait=True, timeout=30)

    def cerrar(self) -> None:
        self._pool.close()

    def conexion(self):
        # Presta una conexión; al salir confirma, o deshace si hubo error
        return self._pool.connection()

    def responde(self) -> bool:
        try:
            with self._pool.connection(timeout=3) as conn:
                conn.execute("SELECT 1")
            return True
        except psycopg.Error:
            return False
