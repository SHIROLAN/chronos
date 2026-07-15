from datetime import UTC, datetime


def hash_password(password: str) -> str:
    import hashlib
    import secrets

    salt = secrets.token_hex(16)
    key = hashlib.pbkdf2_hmac(
        "sha256", password.encode(), salt.encode(), 100000
    )
    return f"{salt}${key.hex()}"


def verify_password(password: str, hashed: str) -> bool:
    import hashlib

    parts = hashed.split("$")
    if len(parts) != 2:
        return False
    salt, key_hex = parts
    key = hashlib.pbkdf2_hmac(
        "sha256", password.encode(), salt.encode(), 100000
    )
    return key.hex() == key_hex
