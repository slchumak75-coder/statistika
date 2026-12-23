from pathlib import Path

from statistika.updates import is_update_installer, update_launcher_command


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


def test_update_launcher_waits_for_the_running_program_before_installing(tmp_path: Path):
    installer = tmp_path / "Statistika-Setup-x64.exe"
    command = update_launcher_command(installer, 4711)
    script = command[-1]

    assert command[0] == "powershell.exe"
    assert "$targetPid = 4711" in script
    assert "while (Get-Process -Id $targetPid" in script
    assert "Start-Sleep -Milliseconds 250" in script
    assert f"Start-Process -FilePath '{installer}'" in script


def test_update_launcher_escapes_apostrophes_in_file_path(tmp_path: Path):
    installer = tmp_path / "user's folder" / "Statistika-Setup-x64.exe"
    script = update_launcher_command(installer, 99)[-1]
    assert "user''s folder" in script
