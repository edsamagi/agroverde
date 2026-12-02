# Hash de contraseñas con PBKDF2-SHA256 (viene con Python, no hay que instalar nada).
# Formato guardado en usuarios.password_hash:  algoritmo$iteraciones$salt$hash
import hashlib
import hmac
import os

ALGORITMO = "pbkdf2_sha256"
ITERACIONES = 200_000


def hashear(password: str) -> str:
    salt = os.urandom(16).hex()
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), ITERACIONES).hex()
    return f"{ALGORITMO}${ITERACIONES}${salt}${digest}"


def verificar(password: str, almacenado: str) -> bool:
    try:
        algoritmo, iteraciones, salt, digest = almacenado.split("$")
        if algoritmo != ALGORITMO:
            return False
        calculado = hashlib.pbkdf2_hmac(
            "sha256", password.encode(), bytes.fromhex(salt), int(iteraciones)
        ).hex()
    except ValueError:
        return False
    return hmac.compare_digest(calculado, digest)
