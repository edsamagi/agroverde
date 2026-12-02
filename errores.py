# Errores propios de la app. Todos heredan de ErrorApp y su mensaje se puede mostrar al usuario;
# cualquier otra excepción es un fallo del programa.


class ErrorApp(Exception):
    """Base: errores cuyo mensaje se puede mostrar al usuario."""


class ErrorValidacion(ErrorApp):
    """Datos inválidos o incompletos (lo lanza el CONTROLADOR)."""


class ErrorPermiso(ErrorApp):
    """El usuario no tiene permiso para esta acción (lo lanza el CONTROLADOR)."""


class ErrorIntegridad(ErrorApp):
    """MySQL rechazó la operación por una restricción (lo lanza la capa db)."""


class ErrorBaseDatos(ErrorApp):
    """No se pudo hablar con MySQL (lo lanza la capa db)."""
