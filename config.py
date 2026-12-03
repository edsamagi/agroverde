# Lee la configuración de la base de datos desde el archivo .env (la clave no va en el código).
# El .env no se entrega ni se sube a Git; se entrega .env.example como plantilla.
import os

_RAIZ = os.path.dirname(os.path.abspath(__file__))


def _cargar_env(ruta: str) -> None:
    if not os.path.exists(ruta):
        return
    with open(ruta, encoding="utf-8") as f:
        for linea in f:
            linea = linea.strip()
            if not linea or linea.startswith("#") or "=" not in linea:
                continue
            clave, valor = linea.split("=", 1)
            os.environ.setdefault(clave.strip(), valor.strip().strip('"').strip("'"))


_cargar_env(os.path.join(_RAIZ, ".env"))

DB_HOST = os.environ.get("DB_HOST", "localhost")
DB_PORT = int(os.environ.get("DB_PORT", "3306"))
DB_USER = os.environ.get("DB_USER", "agroverde_app")
DB_PASSWORD = os.environ.get("DB_PASSWORD", "")
DB_NAME = os.environ.get("DB_NAME", "agroverde")
