# Forma de los datos que entran y salen. FastAPI los valida antes de usarlos.
from datetime import datetime, timezone

from pydantic import BaseModel, Field

from app.dominio.entidades import Prestamo


class Credenciales(BaseModel):
    usuario: str = Field(max_length=50, examples=["ana"])
    clave: str = Field(max_length=72)


class Sesion(BaseModel):
    token: str
    nombre: str
    rol: str


class EquipoSalida(BaseModel):
    codigo: str
    nombre: str
    total: int
    disponibles: int


class EquipoNuevo(BaseModel):
    codigo: str = Field(max_length=10, examples=["TAB"])
    nombre: str = Field(max_length=80, examples=["Tablet"])
    total: int = Field(le=1000, examples=[4])


class ItemPedido(BaseModel):
    codigo: str = Field(max_length=10, examples=["LAP"])
    cantidad: int = Field(le=1000, examples=[1])


class Pedido(BaseModel):
    equipos: list[ItemPedido] = Field(max_length=20)


class PrestamoSalida(BaseModel):
    id: int
    usuario_id: int
    estado: str
    equipos: list[ItemPedido]
    fecha_prestamo: datetime
    fecha_limite: datetime
    fecha_devolucion: datetime | None

    @classmethod
    def desde(cls, p: Prestamo) -> "PrestamoSalida":
        if not p.pendiente:
            estado = "devuelto"
        elif p.atrasado(datetime.now(timezone.utc)):
            estado = "atrasado"
        else:
            estado = "pendiente"

        return cls(
            id=p.id,
            usuario_id=p.usuario_id,
            estado=estado,
            equipos=[ItemPedido(codigo=i.codigo, cantidad=i.cantidad) for i in p.items],
            fecha_prestamo=p.fecha_prestamo,
            fecha_limite=p.fecha_limite,
            fecha_devolucion=p.fecha_devolucion,
        )
