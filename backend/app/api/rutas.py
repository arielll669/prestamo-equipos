# Los endpoints solo traducen: reciben, llaman al caso de uso y responden.
# SOLID - S: aquí no hay reglas ni SQL.
from fastapi import APIRouter, Depends

from app.api.contenedor import Servicios
from app.api.dependencias import obtener_servicios, requiere_rol, usuario_actual
from app.api.esquemas import (
    Credenciales,
    EquipoNuevo,
    EquipoSalida,
    Pedido,
    PrestamoSalida,
    Sesion,
)
from app.dominio.entidades import Item, Usuario

router = APIRouter()


@router.post("/sesion", response_model=Sesion, tags=["sesión"])
def iniciar_sesion(datos: Credenciales, servicios: Servicios = Depends(obtener_servicios)):
    usuario, token = servicios.iniciar_sesion.ejecutar(datos.usuario, datos.clave)
    return Sesion(token=token, nombre=usuario.nombre, rol=usuario.rol)


@router.get("/equipos", response_model=list[EquipoSalida], tags=["equipos"])
def ver_equipos(
    _: Usuario = Depends(usuario_actual),
    servicios: Servicios = Depends(obtener_servicios),
):
    return [EquipoSalida.model_validate(e, from_attributes=True) for e in servicios.consultar_equipos.ejecutar()]


@router.post("/equipos", response_model=EquipoSalida, status_code=201, tags=["equipos"])
def registrar_equipo(
    datos: EquipoNuevo,
    _: Usuario = Depends(requiere_rol("encargado")),
    servicios: Servicios = Depends(obtener_servicios),
):
    equipo = servicios.registrar_equipo.ejecutar(datos.codigo, datos.nombre, datos.total)
    return EquipoSalida.model_validate(equipo, from_attributes=True)


@router.post("/prestamos", response_model=PrestamoSalida, status_code=201, tags=["préstamos"])
def pedir_prestamo(
    pedido: Pedido,
    usuario: Usuario = Depends(requiere_rol("estudiante")),
    servicios: Servicios = Depends(obtener_servicios),
):
    # El estudiante sale del token, no del cuerpo: nadie pide a nombre de otro
    items = [Item(i.codigo.strip().upper(), i.cantidad) for i in pedido.equipos]
    return PrestamoSalida.desde(servicios.solicitar_prestamo.ejecutar(usuario.id, items))


@router.get("/prestamos", response_model=list[PrestamoSalida], tags=["préstamos"])
def ver_prestamos(
    usuario: Usuario = Depends(usuario_actual),
    servicios: Servicios = Depends(obtener_servicios),
):
    # El encargado ve todos; el estudiante solo los suyos
    propio = None if usuario.rol == "encargado" else usuario.id
    return [PrestamoSalida.desde(p) for p in servicios.consultar_prestamos.ejecutar(propio)]


@router.post("/prestamos/{prestamo_id}/devolucion", response_model=PrestamoSalida, tags=["préstamos"])
def devolver_prestamo(
    prestamo_id: int,
    _: Usuario = Depends(requiere_rol("encargado")),
    servicios: Servicios = Depends(obtener_servicios),
):
    return PrestamoSalida.desde(servicios.devolver_prestamo.ejecutar(prestamo_id))
