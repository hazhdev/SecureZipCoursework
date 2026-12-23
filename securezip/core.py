"""Сценарии приложения, которые связывают ZIP, шифрование и запись."""

from pathlib import Path

from .archive import inspect_zip, pack_files
from .crypto import decrypt_container, encrypt_zip
from .storage import write_new_file


def encrypt_files(paths: list[Path], output: Path, password: str) -> None:
    archive = pack_files(paths)
    container = encrypt_zip(archive, password)
    write_new_file(output, container)


def restore_zip(container: Path, output: Path, password: str) -> None:
    archive = decrypt_container(container, password)
    inspect_zip(archive)
    write_new_file(output, archive)


def inspect_container(container: Path, password: str) -> list[tuple[str, int]]:
    archive = decrypt_container(container, password)
    return inspect_zip(archive)
