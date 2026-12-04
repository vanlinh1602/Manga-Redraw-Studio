@echo off
setlocal
set "TOOL_ROOT=%~dp0"
if not exist "%TOOL_ROOT%runtime\g0-python-3.12.10\pythonw.exe" (
  echo Khong tim thay runtime thu nghiem trong thu muc tool.
  exit /b 1
)
if not exist "%TOOL_ROOT%runtime\g0-probe\PySide6" (
  echo Khong tim thay thu vien thu nghiem trong runtime\g0-probe.
  exit /b 1
)
start "" "%TOOL_ROOT%runtime\g0-python-3.12.10\pythonw.exe" "%TOOL_ROOT%bootstrap_m0.py"
