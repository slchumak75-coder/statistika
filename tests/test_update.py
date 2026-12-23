from pathlib import Path

from statistika.updates import is_update_installer


def test_update_accepts_browser_download_duplicate_suffix(tmp_path: Path):
    installer = tmp_path / "Statistika-Setup-x64 (7).exe"
    installer.write_bytes(b"installer")

    assert is_update_installer(installer)


def test_update_rejects_unrelated_executable_or_missing_file(tmp_path: Path):
    unrelated = tmp_path / "Statistika.exe"
    unrelated.write_bytes(b"application")
    assert not is_update_installer(unrelated)
    assert not is_update_installer(tmp_path / "Statistika-Setup-x64.exe")


def test_update_rejects_wrong_file_type(tmp_path: Path):
    installer = tmp_path / "Statistika-Setup-x64.txt"
    installer.write_text("not an executable")

    assert not is_update_installer(installer)
