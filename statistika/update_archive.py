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
    """Wait for the app to exit, replace its executable, and roll back failed starts."""
    def ps_quote(value: Path | str) -> str:
        return "'" + str(value).replace("'", "''") + "'"

    script = " ".join((
        f"$targetPid = {parent_pid};",
        "while (Get-Process -Id $targetPid -ErrorAction SilentlyContinue) { Start-Sleep -Milliseconds 250 };",
        "$temp = Join-Path $env:TEMP ('StatistikaPatch-' + [guid]::NewGuid().ToString('N'));",
        f"$target = {ps_quote(target)};",
        "$backup = Join-Path (Split-Path -LiteralPath $target -Parent) ('.Statistika-' + [guid]::NewGuid().ToString('N') + '.bak');",
        "$ready = Join-Path $temp 'startup-ready';",
        "$backupCreated = $false;",
        "try {",
        f"Expand-Archive -LiteralPath {ps_quote(archive)} -DestinationPath $temp -Force;",
        "Copy-Item -LiteralPath $target -Destination $backup -Force;",
        "$backupCreated = $true;",
        "Copy-Item -LiteralPath (Join-Path $temp 'Statistika.exe') -Destination $target -Force;",
        "$expected = (Get-FileHash -LiteralPath (Join-Path $temp 'Statistika.exe') -Algorithm SHA256).Hash;",
        "$actual = (Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash;",
        "if ($expected -ne $actual) { throw 'Проверка копии программы не пройдена.' };",
        "$process = Start-Process -FilePath $target -ArgumentList ('--update-startup-ready ' + [char]34 + $ready + [char]34) -PassThru;",
        "$deadline = [DateTime]::UtcNow.AddSeconds(45);",
        "while ([DateTime]::UtcNow -lt $deadline -and -not (Test-Path -LiteralPath $ready)) {",
        "if ($process.HasExited) { throw ('Новая версия завершилась при запуске (код ' + $process.ExitCode + ').') };",
        "Start-Sleep -Milliseconds 250",
        "};",
        "if (-not (Test-Path -LiteralPath $ready)) { throw 'Программа не подтвердила запуск за 45 секунд.' };",
        "Remove-Item -LiteralPath $backup -Force -ErrorAction SilentlyContinue;",
        "$backupCreated = $false",
        "} catch {",
        "$errorMessage = $_.Exception.Message;",
        "if ($backupCreated -and (Test-Path -LiteralPath $backup)) {",
        "try {",
        "if ($process -and -not $process.HasExited) { Stop-Process -Id $process.Id -Force; $process.WaitForExit() };",
        "Copy-Item -LiteralPath $backup -Destination $target -Force;",
        "Start-Process -FilePath $target;",
        "Remove-Item -LiteralPath $backup -Force;",
        "$errorMessage = 'Новая версия не запустилась. Восстановлена предыдущая версия. ' + $errorMessage",
        "} catch { $errorMessage = $errorMessage + ' Не удалось автоматически восстановить прежний файл: ' + $_.Exception.Message + ' Резервная копия: ' + $backup }",
        "};",
        "Add-Type -AssemblyName PresentationFramework;",
        "[System.Windows.MessageBox]::Show($errorMessage, 'Ошибка обновления Statistika')",
        "} finally { Remove-Item -LiteralPath $temp -Recurse -Force -ErrorAction SilentlyContinue }",
    ))
    return ["powershell.exe", "-NoLogo", "-NoProfile", "-NonInteractive", "-WindowStyle", "Hidden", "-Command", script]
