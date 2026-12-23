# SecureZip

Учебный проект на Python 3.10+ для создания защищённых архивов. Утилита генерирует пароли, собирает выбранные файлы в ZIP и шифрует ZIP с помощью AES‑256‑GCM. В ней есть интерактивное меню и команды для терминала.

## Быстрый запуск в Git Bash на Windows

Если проект на рабочем столе и в нём уже есть папка `.venv`, выполни эти три команды в Git Bash.

```bash
cd ~/Desktop/SecureZipCoursework
source .venv/Scripts/activate
python -m securezip
```

Откроется меню. Пункт `1` создаёт пароль, `2` шифрует файлы, `3` восстанавливает ZIP, `4` проверяет содержимое. Для выхода нажми `0` и Enter. Если вместо меню видишь справку, попробуй `winpty python -m securezip` в Git Bash.

### Первая установка после распаковки проекта

Если папки `.venv` нет, открой Git Bash в папке с `requirements.txt` и выполни команды ниже. Понадобится Python 3.10+ с командой `py`. Виртуальное окружение в архив для сдачи не входит.

```bash
py -3 -m venv .venv
source .venv/Scripts/activate
python -m pip install -r requirements.txt
python -m securezip
```

### Проверка в Git Bash

Выйди из меню через `0`. В том же терминале запусти тесты.

```bash
python -m unittest discover -s tests -v
```

При успехе увидишь `Ran 8 tests` и `OK`. Для ручной проверки выполняй команды по одной. Скопируй сгенерированный пароль и вводи его по запросу. При шифровании подтверди пароль повторно. Символы при вводе скрыты.

```bash
python -m securezip generate --length 24
python -m securezip encrypt README.md requirements.txt -o secret.szip
python -m securezip inspect secret.szip
python -m securezip decrypt secret.szip -o restored.zip
python -m zipfile -l restored.zip
```

В списке должны быть `README.md` и `requirements.txt`. Повтори `inspect` с неправильным паролем и убедись, что программа сообщает об ошибке. Для повторной демонстрации выбери новые имена выходных файлов. Команда `deactivate` завершает работу с виртуальным окружением.

## Установка и запуск в PowerShell

Открой терминал в папке проекта.

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m securezip
```

Первый запуск без аргументов открывает меню. Для команд ниже можно активировать виртуальное окружение или заменить `python` на `.\.venv\Scripts\python.exe`.

### Сценарий демонстрации в PowerShell

```powershell
Set-Content -LiteralPath demo.txt -Value 'Учебный пример' -Encoding utf8
python -m securezip generate --length 24
python -m securezip encrypt demo.txt -o demo.szip
python -m securezip inspect demo.szip
python -m securezip decrypt demo.szip -o restored.zip
python -m zipfile -l restored.zip
python -m unittest discover -s tests -v
```

После генерации введи полученный пароль в команды шифрования и проверки. Ввод скрыт, а при шифровании пароль запрашивается дважды. Повтори проверку с неверным паролем: команда завершится ошибкой. Для повторной демонстрации укажи новые имена выходных файлов.

## Архитектура

```text
SecureZipCoursework/
├── README.md                 Инструкция и сценарий защиты
├── requirements.txt          Зависимости проекта
├── securezip/
│   ├── __init__.py           Пакет SecureZip
│   ├── __main__.py           Точка входа для python -m securezip
│   ├── cli.py                Меню, команды и скрытый ввод пароля
│   ├── core.py               Сценарии шифрования, проверки и восстановления
│   ├── passwords.py          Генерация случайных паролей
│   ├── archive.py            Упаковка и проверка ZIP
│   ├── crypto.py             Формат SZIP, scrypt и AES-GCM
│   ├── storage.py            Запись файлов с защитой от перезаписи
│   └── errors.py             Общий класс ошибок
└── tests/
    └── test_securezip.py     Проверки команд и обработки ошибок
```

Интерфейс `cli.py` получает параметры от пользователя и передаёт их в `core.py`. Сценарии из `core.py` связывают модули архива, шифрования и записи.

Путь данных: выбранные файлы → ZIP с DEFLATE → AES‑256‑GCM → файл `.szip`. При восстановлении утилита проверяет аутентификационный тег, затем структуру и контрольные суммы ZIP. Только после успешной проверки создаётся выходной ZIP.

## Формат контейнера версии 1

| Смещение | Размер | Содержимое |
|---|---:|---|
| 0 | 4 байта | Сигнатура `SZIP` |
| 4 | 1 байт | Версия формата |
| 5 | 16 байт | Случайная соль scrypt |
| 21 | 12 байт | Случайный nonce AES-GCM |
| 33 | Переменный | Зашифрованный ZIP, затем 16-байтный тег |

scrypt выводит 32-байтный ключ из пароля в UTF-8 и соли. Параметры версии 1: N = 2¹⁷, r = 8, p = 1. На один вывод ключа требуется около 128 МиБ памяти. Это повышает стоимость перебора, а устойчивость всё равно зависит от качества пароля. AES‑GCM аутентифицирует заголовок как AAD, поэтому соль, nonce и содержимое криптографически связаны. Для каждого контейнера генерируются новые соль и nonce. Имена файлов хранятся внутри зашифрованного ZIP.

## Объём и ограничения

Одна операция принимает до 128 явно указанных файлов суммарным объёмом до 64 МиБ. Имена должны быть уникальны без учёта регистра. Утилита хранит ZIP в памяти, читает каждый файл по отдельности и восстанавливает ZIP для открытия обычным архиватором. Исходные файлы сохраняются, существующие выходные файлы защищены от перезаписи. Расшифрованный ZIP содержит открытые данные.

Тесты покрывают сохранение исходных байтов, неправильный пароль, изменение соли, nonce и тега, повреждённый заголовок, ограничения ZIP и защиту существующего файла. В тесте сценария CLI ввод пароля подменяется, а запись файлов, ZIP и криптография выполняются по-настоящему.

## Источники

- [Документация AESGCM из библиотеки cryptography](https://cryptography.io/en/latest/hazmat/primitives/aead/#cryptography.hazmat.primitives.ciphers.aead.AESGCM)
- [Параметры scrypt в рекомендациях OWASP](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html#scrypt)
