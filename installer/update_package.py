"""Создание архива обновления, заменяющего только исполняемый файл."""

from __future__ import annotations

import argparse
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


def create_update_package(application: Path, instructions: Path, destination: Path) -> None:
    if not application.is_file() or not instructions.is_file():
        raise FileNotFoundError("Нужны Statistika.exe и инструкция обновления.")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(destination, "w", compression=ZIP_DEFLATED) as package:
        package.write(application, "Statistika.exe")
        package.write(instructions, "ИНСТРУКЦИЯ.txt")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("application", type=Path)
    parser.add_argument("instructions", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    create_update_package(args.application, args.instructions, args.destination)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
