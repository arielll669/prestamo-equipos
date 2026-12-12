# Raíz de composición: el único lugar que conoce las clases concretas.
# SOLID - D: aquí se decide qué implementación recibe cada caso de uso.
from dataclasses import dataclass

from app.aplicacion.consultas import ConsultarEquipos, ConsultarPrestamos
from app.aplicacion.devolver_prestamo import DevolverPrestamo
from app.aplicacion.iniciar_sesion import IniciarSesion
from app.aplicacion.registrar_equipo import RegistrarEquipo
from app.aplicacion.solicitar_prestamo import SolicitarPrestamo
from app.config import Config
from app.dominio.reglas import reglas_por_defecto
from app.dominio.seguridad import GestorTokens
from app.infraestructura.base_datos import BaseDatos
from app.infraestructura.observados import (
    DevolverPrestamoObservado,
    IniciarSesionObservado,
    SolicitarPrestamoObservado,
)
from app.infraestructura.postgres import (
    CredencialesPostgres,
    LectorEquiposPostgres,
    LectorPrestamosPostgres,
    UnidadPostgres,
)
from app.infraestructura.seguridad import TokensJwt, VerificadorBcrypt


@dataclass(frozen=True)
class Servicios:
    tokens: GestorTokens
    iniciar_sesion: IniciarSesion
    consultar_equipos: ConsultarEquipos
    consultar_prestamos: ConsultarPrestamos
    solicitar_prestamo: SolicitarPrestamo
    devolver_prestamo: DevolverPrestamo
    registrar_equipo: RegistrarEquipo


def crear_servicios(config: Config, base_datos: BaseDatos) -> Servicios:
    tokens = TokensJwt(config.jwt_secreto, config.jwt_minutos)

    def nueva_unidad():
        return UnidadPostgres(base_datos)

    return Servicios(
        tokens=tokens,
        iniciar_sesion=IniciarSesionObservado(
            IniciarSesion(CredencialesPostgres(base_datos), VerificadorBcrypt(), tokens)
        ),
        consultar_equipos=ConsultarEquipos(LectorEquiposPostgres(base_datos)),
        consultar_prestamos=ConsultarPrestamos(LectorPrestamosPostgres(base_datos)),
        solicitar_prestamo=SolicitarPrestamoObservado(
            SolicitarPrestamo(nueva_unidad, reglas_por_defecto())
        ),
        devolver_prestamo=DevolverPrestamoObservado(DevolverPrestamo(nueva_unidad)),
        registrar_equipo=RegistrarEquipo(nueva_unidad),
    )
