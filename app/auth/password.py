import hashlib
import hmac
import secrets


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    key = hashlib.pbkdf2_hmac(
        "sha256", password.encode(), salt.encode(), 600000
    )
    return f"{salt}${key.hex()}"


def verify_password(password: str, hashed: str) -> bool:
    parts = hashed.split("$")
    if len(parts) != 2:
        return False
    salt, key_hex = parts
    key = hashlib.pbkdf2_hmac(
        "sha256", password.encode(), salt.encode(), 600000
    )
    return hmac.compare_digest(key.hex(), key_hex)
