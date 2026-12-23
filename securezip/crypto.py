"""Формат контейнера SZIP, вывод ключа и AES-GCM."""

import secrets
import struct
from pathlib import Path

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

from .archive import MAX_ZIP
from .errors import SecureZipError

MAGIC = b"SZIP"
VERSION = 1
HEADER = struct.Struct(">4sB16s12s")
TAG_SIZE = 16

def _derive_key(password: str, salt: bytes) -> bytes:
    encoded = password.encode("utf-8")
    if not 1 <= len(encoded) <= 1024:
        raise SecureZipError("Пароль должен занимать от 1 до 1024 байт в UTF-8.")
    return Scrypt(salt=salt, length=32, n=2**17, r=8, p=1).derive(encoded)

def encrypt_zip(zip_data: bytes, password: str) -> bytes:
    if len(zip_data) > MAX_ZIP:
        raise SecureZipError("ZIP превышает размер, допустимый для контейнера.")
    salt = secrets.token_bytes(16)
    nonce = secrets.token_bytes(12)
    header = HEADER.pack(MAGIC, VERSION, salt, nonce)
    key = _derive_key(password, salt)
    return header + AESGCM(key).encrypt(nonce, zip_data, header)

def decrypt_container(path: Path, password: str) -> bytes:
    with path.open("rb") as container:
        data = container.read(HEADER.size + MAX_ZIP + TAG_SIZE + 1)
    if not HEADER.size + TAG_SIZE <= len(data) <= HEADER.size + MAX_ZIP + TAG_SIZE:
        raise SecureZipError("Некорректный размер контейнера.")
    header = data[:HEADER.size]
    magic, version, salt, nonce = HEADER.unpack(header)
    if magic != MAGIC or version != VERSION:
        raise SecureZipError("Формат или версия контейнера не поддерживаются.")
    key = _derive_key(password, salt)
    try:
        return AESGCM(key).decrypt(nonce, data[HEADER.size:], header)
    except InvalidTag as error:
        raise SecureZipError("Неверный пароль или контейнер повреждён.") from error
