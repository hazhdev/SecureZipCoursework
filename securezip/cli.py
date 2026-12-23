"""Консольный интерфейс SecureZip."""

import argparse
import getpass
import sys
import warnings
from pathlib import Path

from .core import encrypt_files, inspect_container, restore_zip
from .errors import SecureZipError
from .passwords import generate_password


def read_password(confirm: bool = False) -> str:
    if not sys.stdin.isatty():
        raise SecureZipError("Введите пароль в интерактивном терминале.")
    with warnings.catch_warnings():
        warnings.simplefilter("error", getpass.GetPassWarning)
        password = getpass.getpass("Пароль: ")
        if confirm:
            if len(password) < 16:
                raise SecureZipError("Для нового архива нужен пароль от 16 символов.")
            if password != getpass.getpass("Повторите пароль: "):
                raise SecureZipError("Пароли не совпадают.")
    return password


def run(args: argparse.Namespace) -> None:
    if args.command == "generate":
        print(generate_password(args.length))
        return

    if args.command == "encrypt":
        encrypt_files(args.files, args.output, read_password(confirm=True))
        print(f"Создан контейнер: {args.output}")
        return

    password = read_password()
    if args.command == "decrypt":
        restore_zip(args.container, args.output, password)
        print(f"Восстановлен ZIP: {args.output}")
    else:
        entries = inspect_container(args.container, password)
        for name, size in entries:
            print(f"{name!r} — {size:,} байт")
        print(f"Архив проверен. Файлов: {len(entries)}.")


def menu() -> None:
    actions = {"1": "generate", "2": "encrypt", "3": "decrypt", "4": "inspect"}
    while True:
        print("\nSecureZip\n1. Пароль\n2. Зашифровать файлы\n3. Восстановить ZIP\n4. Проверить контейнер\n0. Выход")
        choice = input("Выберите действие: ").strip()
        if choice == "0":
            return
        if choice not in actions:
            print("Выберите пункт от 0 до 4.")
            continue

        args = argparse.Namespace(command=actions[choice])
        try:
            if args.command == "generate":
                args.length = int(input("Длина [24]: ").strip() or "24")
            elif args.command == "encrypt":
                args.files = []
                print("Введите путь к каждому файлу отдельно. Пустая строка завершает ввод.")
                while value := input("Файл: ").strip():
                    args.files.append(Path(value.strip('"')))
                args.output = Path(input("Куда сохранить .szip: ").strip().strip('"'))
            else:
                args.container = Path(input("Путь к .szip: ").strip().strip('"'))
                if args.command == "decrypt":
                    args.output = Path(input("Куда сохранить .zip: ").strip().strip('"'))
            run(args)
        except (SecureZipError, OSError, ValueError, getpass.GetPassWarning) as error:
            print(f"Ошибка: {error}", file=sys.stderr)


def make_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Генератор паролей и защищённые ZIP-архивы.")
    sub = parser.add_subparsers(dest="command")
    generate = sub.add_parser("generate", help="сгенерировать случайный пароль")
    generate.add_argument("--length", type=int, default=24)
    encrypt = sub.add_parser("encrypt", help="упаковать файлы и зашифровать ZIP")
    encrypt.add_argument("files", nargs="+", type=Path)
    encrypt.add_argument("-o", "--output", required=True, type=Path)
    decrypt = sub.add_parser("decrypt", help="проверить контейнер и восстановить ZIP")
    decrypt.add_argument("container", type=Path)
    decrypt.add_argument("-o", "--output", required=True, type=Path)
    inspect = sub.add_parser("inspect", help="проверить контейнер и показать список файлов")
    inspect.add_argument("container", type=Path)
    return parser


def main() -> int:
    args = make_parser().parse_args()
    try:
        if args.command:
            run(args)
        elif sys.stdin.isatty():
            menu()
        else:
            make_parser().print_help()
        return 0
    except (SecureZipError, OSError, getpass.GetPassWarning) as error:
        print(f"Ошибка: {error}", file=sys.stderr)
        return 1
    except (KeyboardInterrupt, EOFError):
        print("\nОперация прервана.", file=sys.stderr)
        return 130
