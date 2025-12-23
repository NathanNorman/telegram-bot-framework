"""Security utilities for credential encryption."""

from __future__ import annotations

from cryptography.fernet import Fernet

from bot.config import config


def get_fernet() -> Fernet | None:
    """Get Fernet instance for encryption/decryption."""
    if not config.has_encryption:
        return None
    return Fernet(config.encryption_key.encode())


def encrypt(value: str) -> str:
    """Encrypt a string value."""
    fernet = get_fernet()
    if fernet is None:
        return value
    return fernet.encrypt(value.encode()).decode()


def decrypt(value: str) -> str:
    """Decrypt an encrypted string value."""
    fernet = get_fernet()
    if fernet is None:
        return value
    return fernet.decrypt(value.encode()).decode()


def generate_key() -> str:
    """Generate a new Fernet encryption key."""
    return Fernet.generate_key().decode()
