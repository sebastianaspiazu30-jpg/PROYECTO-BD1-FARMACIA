"""
seguridad.py
------------
Funciones para nunca guardar contraseñas en texto plano.

Usamos PBKDF2-HMAC-SHA256 (viene incluido en la librería estándar de
Python, en el módulo `hashlib`, así que no depende de instalar nada
externo como bcrypt). Es el mismo tipo de algoritmo recomendado por
OWASP para hashing de contraseñas cuando no se quiere agregar una
dependencia extra al proyecto.

Cómo funciona, en corto:
1. Generamos un "salt" (sal) aleatorio distinto para cada usuario.
2. Combinamos la contraseña + la sal y las pasamos 200.000 veces por
   la función hash SHA-256 (esto hace que probar contraseñas por
   fuerza bruta sea mucho más lento para un atacante).
3. Guardamos el hash resultante y la sal (nunca la contraseña).
4. Para verificar un login, repetimos el mismo proceso con la
   contraseña ingresada y comparamos el resultado.
"""

import hashlib
import secrets

_ITERACIONES = 200_000


def hash_password(password: str) -> tuple[str, str]:
    """
    Genera (password_hash, salt) a partir de una contraseña en texto
    plano. Ambos valores se guardan en la tabla `usuarios`.
    """
    salt = secrets.token_hex(16)  # 16 bytes -> 32 caracteres hex
    hash_bytes = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        _ITERACIONES,
    )
    return hash_bytes.hex(), salt


def verify_password(password: str, password_hash: str, salt: str) -> bool:
    """
    Verifica si `password` corresponde al hash guardado, repitiendo
    el mismo proceso con la sal original.
    """
    hash_bytes = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        _ITERACIONES,
    )
    # compare_digest evita "timing attacks" (comparar de forma que no
    # se filtre información por cuánto tarda la comparación)
    return secrets.compare_digest(hash_bytes.hex(), password_hash)
