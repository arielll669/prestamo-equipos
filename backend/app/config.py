# SOLID - S (responsabilidad única): este archivo solo lee la configuración.
# Si cambia cómo se configura el sistema, solo se toca aquí.
import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Config:
    database_url: str
    jwt_secreto: str
    jwt_minutos: int


def cargar_config() -> Config:
    return Config(
        database_url=os.environ["DATABASE_URL"],
        jwt_secreto=os.environ["JWT_SECRETO"],
        jwt_minutos=int(os.environ.get("JWT_MINUTOS", "60")),
    )
