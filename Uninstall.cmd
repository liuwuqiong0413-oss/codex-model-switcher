@echo off
if exist "%~dp0Switcher.exe" (
    start "" "%~dp0Switcher.exe" --uninstall
) else (
    start "" "%~dp0dist\CodexModelSwitcher\Switcher.exe" --uninstall
)
