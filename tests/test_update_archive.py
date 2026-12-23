from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from statistika.update_archive import is_valid_update_archive, update_launcher_command


def create_archive(path: Path, *, binary_name: str = "Statistika.exe") -> None:
    with ZipFile(path, "w", ZIP_DEFLATED) as archive:
        archive.writestr(binary_name, b"new executable")
        archive.writestr("ИНСТРУКЦИЯ.txt", "replace the app executable")


def test_update_archive_accepts_only_patch_file_contents(tmp_path: Path):
    patch = tmp_path / "Statistika-Update-Windows-x64.zip"
    create_archive(patch)
    assert is_valid_update_archive(patch)

    extra = tmp_path / "with-setup.zip"
    with ZipFile(extra, "w") as archive:
        archive.writestr("Statistika.exe", b"exe")
        archive.writestr("ИНСТРУКЦИЯ.txt", "instructions")
        archive.writestr("Setup.exe", b"installer")
    assert not is_valid_update_archive(extra)


def test_update_archive_rejects_missing_corrupt_and_non_zip_files(tmp_path: Path):
    invalid = tmp_path / "bad.zip"
    invalid.write_bytes(b"not a zip archive")
    not_zip = tmp_path / "patch.txt"
    not_zip.write_text("not zip")

    assert not is_valid_update_archive(invalid)
    assert not is_valid_update_archive(not_zip)
    assert not is_valid_update_archive(tmp_path / "missing.zip")


def test_patch_launcher_waits_then_extracts_and_replaces_only_exe(tmp_path: Path):
    archive = tmp_path / "patch.zip"
    target = tmp_path / "installed" / "Statistika.exe"
    script = update_launcher_command(archive, target, 321)[-1]

    assert "$targetPid = 321" in script
    assert "while (Get-Process -Id $targetPid" in script
    assert "Expand-Archive -LiteralPath" in script
    assert "DestinationPath $temp -Force" in script
    assert "-Destination $target -Force" in script
    assert "-ArgumentList ('--update-startup-ready ' + [char]34 + $ready + [char]34) -PassThru" in script
    assert "Get-FileHash -LiteralPath $target" in script
    assert "Copy-Item -LiteralPath $backup -Destination $target -Force" in script
    assert "Восстановлена предыдущая версия" in script
    assert "Statistika-Setup" not in script
