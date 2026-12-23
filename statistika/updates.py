"""Проверка выбранного локального установщика приложения."""

from pathlib import Path


def is_update_installer(path: Path) -> bool:
    """Accept only a Statistika Setup executable, including browser duplicate suffixes."""
    return (
        path.is_file()
        and path.suffix.casefold() == ".exe"
        and path.name.casefold().startswith("statistika-setup-x64")
    )


def update_launcher_command(installer: Path, parent_pid: int) -> list[str]:
    """Start Setup only after this application process has released its executable."""
    path = str(installer).replace("'", "''")
    script = (
        f"$targetPid = {parent_pid}; "
        "while (Get-Process -Id $targetPid -ErrorAction SilentlyContinue) { "
        "Start-Sleep -Milliseconds 250 }; "
        f"Start-Process -FilePath '{path}'"
    )
    return ["powershell.exe", "-NoLogo", "-NoProfile", "-NonInteractive", "-WindowStyle", "Hidden", "-Command", script]
