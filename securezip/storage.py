"""Запись результатов с защитой от перезаписи."""

from pathlib import Path

def write_new_file(path: Path, data: bytes) -> None:
    """Создаёт новый файл, не перезаписывая существующий."""
    stream = path.open("xb")
    try:
        with stream:
            stream.write(data)
    except (OSError, KeyboardInterrupt):
        path.unlink(missing_ok=True)
        raise
