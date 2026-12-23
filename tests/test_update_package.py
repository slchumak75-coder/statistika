from pathlib import Path
from zipfile import ZipFile

import pytest

from installer.update_package import create_update_package


def test_update_package_contains_only_program_binary_and_instructions(tmp_path: Path):
    exe = tmp_path / "dist" / "Statistika.exe"
    instructions = tmp_path / "UPDATE-INSTRUCTIONS.txt"
    output = tmp_path / "dist" / "Statistika-Update-Windows-x64.zip"
    exe.parent.mkdir()
    exe.write_bytes(b"new executable")
    instructions.write_text("close, extract, replace", encoding="utf-8")

    create_update_package(exe, instructions, output)

    with ZipFile(output) as archive:
        assert archive.namelist() == ["Statistika.exe", "ИНСТРУКЦИЯ.txt"]
        assert archive.read("Statistika.exe") == b"new executable"
        assert archive.read("ИНСТРУКЦИЯ.txt").decode("utf-8") == "close, extract, replace"


def test_update_package_requires_both_inputs(tmp_path: Path):
    with pytest.raises(FileNotFoundError):
        create_update_package(tmp_path / "missing.exe", tmp_path / "missing.txt", tmp_path / "out.zip")
