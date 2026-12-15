@echo off
if exist "%~dp0Switcher.exe" (
    start "" "%~dp0Switcher.exe" --install
) else (
    start "" "%~dp0dist\CodexModelSwitcher\Switcher.exe" --install
)
