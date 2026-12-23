"""Проверка архива локального обновления и подготовка безопасного запуска."""

from __future__ import annotations

from pathlib import Path
from zipfile import BadZipFile, ZipFile


def is_valid_update_archive(path: Path) -> bool:
    """Accept only a complete patch containing the app binary and its short instructions."""
    if not path.is_file() or path.suffix.casefold() != ".zip":
        return False
    try:
        with ZipFile(path) as archive:
            files = [item for item in archive.infolist() if not item.is_dir()]
            if {item.filename for item in files} != {"Statistika.exe", "ИНСТРУКЦИЯ.txt"}:
                return False
            return archive.testzip() is None
    except (BadZipFile, OSError):
        return False


def update_launcher_command(archive: Path, target: Path, parent_pid: int) -> list[str]:
    """Wait for the app to exit, replace only its executable, then reopen it."""
    def ps_quote(value: Path) -> str:
        return "'" + str(value).replace("'", "''") + "'"

    script = (
        f"$targetPid = {parent_pid}; "
        "while (Get-Process -Id $targetPid -ErrorAction SilentlyContinue) { Start-Sleep -Milliseconds 250 }; "
        "$temp = Join-Path $env:TEMP ('StatistikaPatch-' + [guid]::NewGuid().ToString('N')); "
        "try { "
        f"Expand-Archive -LiteralPath {ps_quote(archive)} -DestinationPath $temp -Force; "
        f"Copy-Item -LiteralPath (Join-Path $temp 'Statistika.exe') -Destination {ps_quote(target)} -Force; "
        f"Start-Process -FilePath {ps_quote(target)} "
        "} catch { "
        "Add-Type -AssemblyName PresentationFramework; "
        "[System.Windows.MessageBox]::Show($_.Exception.Message, 'Ошибка обновления Statistika') "
        "} finally { Remove-Item -LiteralPath $temp -Recurse -Force -ErrorAction SilentlyContinue }"
    )
    return ["powershell.exe", "-NoLogo", "-NoProfile", "-NonInteractive", "-WindowStyle", "Hidden", "-Command", script]
