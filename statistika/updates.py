"""Поиск локального установщика приложения."""

from pathlib import Path


def find_update_installer(downloads: Path | None = None) -> Path | None:
    """Newest official-named Setup already present in the user's Downloads folder."""
    downloads = downloads or (Path.home() / "Downloads")
    candidates = (path for path in downloads.glob("Statistika-Setup-x64*.exe") if path.is_file())
    return max(candidates, key=lambda path: path.stat().st_mtime, default=None)
