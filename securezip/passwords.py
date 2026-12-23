"""Генератор паролей."""

import secrets
import string

from .errors import SecureZipError

PASSWORD_GROUPS = (string.ascii_lowercase, string.ascii_uppercase, string.digits, "!@#$%^&*+-_")

def generate_password(length: int = 24) -> str:
    """Выбирает пароль случайно среди строк со всеми четырьмя группами."""
    if not 16 <= length <= 128:
        raise SecureZipError("Длина пароля должна быть от 16 до 128.")
    alphabet = "".join(PASSWORD_GROUPS)
    while True:
        candidate = "".join(secrets.choice(alphabet) for _ in range(length))
        if all(any(char in group for char in candidate) for group in PASSWORD_GROUPS):
            return candidate
