# Conexión a MySQL (pool de conexiones). Solo los modelos importan este módulo.
#   consultar()   SELECT, devuelve lista de diccionarios
#   ejecutar()    INSERT / UPDATE / DELETE sueltos
#   transaccion() varias sentencias que se guardan juntas o no se guarda ninguna
# Los valores siempre viajan aparte del SQL (%s) para evitar inyección SQL.
from contextlib import contextmanager

import mysql.connector
from mysql.connector import pooling

import config
from errores import ErrorBaseDatos, ErrorIntegridad

_pool = None

# código de error de MySQL -> mensaje para el usuario
_MENSAJES_INTEGRIDAD = {
    1062: "Ya existe un registro con esos datos.",
    1451: "No se puede eliminar: tiene registros asociados.",
    1452: "Uno de los datos relacionados no existe.",
    3819: "Un valor no cumple las reglas de la base de datos.",
}


def _obtener_pool():
    global _pool
    if _pool is None:
        _pool = pooling.MySQLConnectionPool(
            pool_name="agroverde",
            pool_size=5,
            host=config.DB_HOST,
            port=config.DB_PORT,
            user=config.DB_USER,
            password=config.DB_PASSWORD,
            database=config.DB_NAME,
            charset="utf8mb4",
        )
    return _pool


def _conexion():
    try:
        return _obtener_pool().get_connection()
    except mysql.connector.Error as e:
        raise ErrorBaseDatos(
            "No se pudo conectar a la base de datos. "
            "Revisa que MySQL esté encendido y que el archivo .env sea correcto."
        ) from e


def _traducir(e: mysql.connector.Error) -> Exception:
    if isinstance(e, mysql.connector.IntegrityError) or e.errno in _MENSAJES_INTEGRIDAD:
        return ErrorIntegridad(_MENSAJES_INTEGRIDAD.get(e.errno, "La base de datos rechazó el dato."))
    return ErrorBaseDatos("Error en la base de datos.")


def consultar(sql: str, params: tuple = ()) -> list[dict]:
    conn = _conexion()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute(sql, params)
        return cur.fetchall()
    except mysql.connector.Error as e:
        raise _traducir(e) from e
    finally:
        conn.close()  # devuelve la conexión al pool


def ejecutar(sql: str, params: tuple = ()) -> int:
    conn = _conexion()
    try:
        cur = conn.cursor()
        cur.execute(sql, params)
        conn.commit()
        return cur.rowcount
    except mysql.connector.Error as e:
        conn.rollback()
        raise _traducir(e) from e
    finally:
        conn.close()


@contextmanager
def transaccion():
    """with transaccion() as cur: ...  -> commit al salir, rollback si hay error."""
    conn = _conexion()
    try:
        cur = conn.cursor(dictionary=True)
        yield cur
        conn.commit()
    except mysql.connector.Error as e:
        conn.rollback()
        raise _traducir(e) from e
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
