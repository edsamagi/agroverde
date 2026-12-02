# Datos del usuario que inició sesión. Se crea en el login (auth_controller.iniciar_sesion)
# y el navegador la guarda mientras la persona use la app.
#
# El id_tenant de las consultas sale siempre de aquí, nunca de un campo del formulario.
from dataclasses import dataclass

ROL_SUPER_ADMIN = "SUPER_ADMIN"  # administrador de la app: no pertenece a ninguna empresa
ROL_AGRONOMO = "AGRONOMO"


@dataclass(frozen=True)
class Sesion:
    id_usuario: str
    id_tenant: str | None   # None solo para el administrador de la app
    rol: str
    nombre: str
    empresa: str | None

    @property
    def es_super_admin(self) -> bool:
        return self.rol == ROL_SUPER_ADMIN
