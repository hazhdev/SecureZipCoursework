import argparse
import contextlib
import io
import string
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from securezip.archive import inspect_zip, pack_files
from securezip.cli import run
from securezip.crypto import HEADER, decrypt_container, encrypt_zip
from securezip.errors import SecureZipError
from securezip.passwords import PASSWORD_GROUPS, generate_password
from securezip.storage import write_new_file

PASSWORD = "Учебный пароль Q8-29+!"


class SecureZipTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.directory = Path(temp.name)
        self.text = self.directory / "заметки.txt"
        self.text.write_text("Демонстрация SecureZip", encoding="utf-8")
        self.binary = self.directory / "data.bin"
        self.binary.write_bytes(bytes(range(256)))

    def test_password_generator(self):
        password = generate_password(32)
        self.assertEqual(len(password), 32)
        for group in PASSWORD_GROUPS:
            self.assertTrue(any(char in group for char in password))
        self.assertTrue(all(char in string.printable for char in password))
        with self.assertRaises(SecureZipError):
            generate_password(15)

    def test_cli_command_flow_restores_original_bytes(self):
        container = self.directory / "coursework.szip"
        output = self.directory / "restored.zip"
        messages = io.StringIO()
        with patch("securezip.cli.read_password", return_value=PASSWORD), contextlib.redirect_stdout(messages):
            run(argparse.Namespace(command="encrypt", files=[self.text, self.binary], output=container))
            run(argparse.Namespace(command="inspect", container=container))
            run(argparse.Namespace(command="decrypt", container=container, output=output))
        self.assertIn("заметки.txt", messages.getvalue())
        with zipfile.ZipFile(output) as restored:
            self.assertEqual(restored.read(self.text.name), self.text.read_bytes())
            self.assertEqual(restored.read(self.binary.name), self.binary.read_bytes())
        self.assertEqual(self.binary.read_bytes(), bytes(range(256)))

    def test_wrong_password_and_tampering_fail(self):
        archive = pack_files([self.text])
        encrypted = encrypt_zip(archive, PASSWORD)
        container = self.directory / "archive.szip"
        container.write_bytes(encrypted)
        with self.assertRaisesRegex(SecureZipError, "Неверный пароль"):
            decrypt_container(container, "wrong password")

        for offset in (5, HEADER.size - 1, -1):
            with self.subTest(offset=offset):
                changed = bytearray(encrypted)
                changed[offset] ^= 1
                container.write_bytes(changed)
                output = self.directory / "must-not-exist.zip"
                with patch("securezip.cli.read_password", return_value=PASSWORD):
                    with self.assertRaisesRegex(SecureZipError, "контейнер повреждён"):
                        run(argparse.Namespace(command="decrypt", container=container, output=output))
                self.assertFalse(output.exists())

    def test_repeated_encryption_uses_fresh_salt_and_nonce(self):
        archive = pack_files([self.text])
        first = HEADER.unpack_from(encrypt_zip(archive, PASSWORD))
        second = HEADER.unpack_from(encrypt_zip(archive, PASSWORD))
        self.assertNotEqual(first[2], second[2])
        self.assertNotEqual(first[3], second[3])

    def test_truncated_and_unknown_versions(self):
        container = self.directory / "broken.szip"
        container.write_bytes(b"SZIP")
        with self.assertRaisesRegex(SecureZipError, "размер"):
            decrypt_container(container, PASSWORD)
        container.write_bytes(HEADER.pack(b"SZIP", 255, bytes(16), bytes(12)) + bytes(16))
        with self.assertRaisesRegex(SecureZipError, "версия"):
            decrypt_container(container, PASSWORD)

    def test_duplicate_names_and_input_limit(self):
        other = self.directory / "другая папка"
        other.mkdir()
        duplicate = other / self.text.name
        duplicate.write_bytes(b"other")
        with self.assertRaisesRegex(SecureZipError, "совпадают"):
            pack_files([self.text, duplicate])
        with patch("securezip.archive.MAX_INPUT", 10):
            with self.assertRaisesRegex(SecureZipError, "Размер"):
                pack_files([self.binary])

    def test_invalid_zip_entry_path(self):
        archive = io.BytesIO()
        with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as content:
            content.writestr("../escape.txt", b"example")
        with self.assertRaisesRegex(SecureZipError, "Недопустимое имя"):
            inspect_zip(archive.getvalue())

    def test_existing_file_is_not_overwritten(self):
        with self.assertRaises(FileExistsError):
            write_new_file(self.binary, b"replacement")
        self.assertEqual(self.binary.read_bytes(), bytes(range(256)))


if __name__ == "__main__":
    unittest.main()
