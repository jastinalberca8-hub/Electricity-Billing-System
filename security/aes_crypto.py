import os
from cryptography.fernet import Fernet, InvalidToken


class AESEncryptionError(Exception):
    """Raised when AES encryption or decryption fails."""


def _get_cipher() -> Fernet:
    key = os.getenv("AES_ENCRYPTION_KEY", "").strip()
    if not key:
        raise AESEncryptionError("AES_ENCRYPTION_KEY is missing from environment variables.")
    return Fernet(key.encode("utf-8"))


def encrypt_aes(plaintext: str) -> str:
    if plaintext is None or plaintext == "":
        return ""
    cipher = _get_cipher()
    return cipher.encrypt(str(plaintext).encode("utf-8")).decode("utf-8")


def decrypt_aes(token: str) -> str:
    if token is None or token == "":
        return ""
    cipher = _get_cipher()
    try:
        return cipher.decrypt(token.encode("utf-8")).decode("utf-8")
    except InvalidToken as exc:
        raise AESEncryptionError("Invalid or corrupted AES encrypted payload.") from exc