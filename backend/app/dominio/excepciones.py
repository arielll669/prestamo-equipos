# Errores propios del negocio. Se agrupan por tipo para que la API pueda
# responder a cada grupo con su código HTTP sin conocer cada error.
# SOLID - L: cualquier error hijo se puede atrapar como ErrorDominio.


class ErrorDominio(Exception):
    """Base de todos los errores del negocio."""


class SolicitudInvalida(ErrorDominio):
    """Los datos enviados no tienen sentido."""


class NoEncontrado(ErrorDominio):
    """Se pidió algo que no existe."""


class Conflicto(ErrorDominio):
    """La petición es correcta, pero el estado actual no la permite."""


class SinDisponibilidad(Conflicto):
    pass


class LimiteSuperado(Conflicto):
    pass


class PrestamoAtrasado(Conflicto):
    pass


class PrestamoYaDevuelto(Conflicto):
    pass


class EquipoDuplicado(Conflicto):
    pass


class NoAutenticado(ErrorDominio):
    """No sabemos quién hace la petición."""


class SinPermiso(ErrorDominio):
    """Sabemos quién es, pero no puede hacer eso."""
