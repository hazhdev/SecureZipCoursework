"""Упаковка и проверка содержимого ZIP."""

import io
import re
import unicodedata
import zipfile
from pathlib import Path

from .errors import SecureZipError

MAX_INPUT = 64 * 1024 * 1024
MAX_ZIP = MAX_INPUT + 1024 * 1024
MAX_FILES = 128
INVALID_NAME = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
RESERVED_NAME = re.compile(r"(CON|PRN|AUX|NUL|COM[0-9¹²³]|LPT[0-9¹²³])", re.IGNORECASE)

def _name_key(name: str) -> str:
    """Проверяет переносимость имени и нормализует его для поиска дубликатов."""
    stem = name.partition(".")[0].rstrip()
    if (
        not name
        or name.endswith((" ", "."))
        or INVALID_NAME.search(name)
        or RESERVED_NAME.fullmatch(stem)
    ):
        raise SecureZipError(f"Недопустимое имя файла: {name!r}.")
    return unicodedata.normalize("NFC", name).casefold()

def pack_files(paths: list[Path]) -> bytes:
    if not 1 <= len(paths) <= MAX_FILES:
        raise SecureZipError(f"Выберите от 1 до {MAX_FILES} файлов.")
    seen: set[str] = set()
    size = 0
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in paths:
            if not path.is_file():
                raise SecureZipError(f"Ожидался обычный файл: {path}.")
            key = _name_key(path.name)
            if key in seen:
                raise SecureZipError(f"Имена файлов совпадают: {path.name}.")
            seen.add(key)
            with path.open("rb") as source:
                data = source.read(MAX_INPUT - size + 1)
            size += len(data)
            if size > MAX_INPUT:
                raise SecureZipError("Размер исходных файлов превышает 64 МиБ.")
            info = zipfile.ZipInfo(path.name)
            archive.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=6)
    return buffer.getvalue()

def inspect_zip(data: bytes) -> list[tuple[str, int]]:
    """Проверяет ограничения ZIP и контрольные суммы записей."""
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            entries = archive.infolist()
            if not 1 <= len(entries) <= MAX_FILES:
                raise SecureZipError("Недопустимое число записей в ZIP.")
            if sum(entry.file_size for entry in entries) > MAX_INPUT:
                raise SecureZipError("Распакованный ZIP превышает 64 МиБ.")
            names = [_name_key(entry.filename) for entry in entries]
            if len(set(names)) != len(names):
                raise SecureZipError("В ZIP повторяются имена файлов.")
            if any(entry.compress_type != zipfile.ZIP_DEFLATED or entry.flag_bits & 1
                   for entry in entries):
                raise SecureZipError("Неподдерживаемый тип записи ZIP.")
            if archive.testzip() is not None:
                raise SecureZipError("Нарушена контрольная сумма записи ZIP.")
            return [(entry.filename, entry.file_size) for entry in entries]
    except (zipfile.BadZipFile, RuntimeError, OSError, EOFError, NotImplementedError) as error:
        raise SecureZipError("Не удалось прочитать ZIP внутри контейнера.") from error
