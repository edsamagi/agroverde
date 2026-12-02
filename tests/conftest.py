"""Las pruebas de controladores no necesitan MySQL: simulan el modelo.
Si mysql-connector no está instalado, se coloca un reemplazo vacío solo para poder importar."""
import os
import sys
import types

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    import mysql.connector  # noqa: F401
except ImportError:
    mysql = types.ModuleType("mysql")
    conector = types.ModuleType("mysql.connector")
    conector.Error = type("Error", (Exception,), {})
    conector.IntegrityError = type("IntegrityError", (conector.Error,), {})
    conector.pooling = types.ModuleType("mysql.connector.pooling")
    mysql.connector = conector
    sys.modules.update({"mysql": mysql, "mysql.connector": conector,
                        "mysql.connector.pooling": conector.pooling})
