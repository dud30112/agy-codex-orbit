@echo off
setlocal EnableExtensions DisableDelayedExpansion

set "SCRIPT_DIR=%~dp0"
set "PY_BIN="

if defined PYTHON_BIN (
    "%PYTHON_BIN%" -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)" >nul 2>nul
    if not errorlevel 1 set "PY_BIN=%PYTHON_BIN%"
)

if not defined PY_BIN (
    python -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)" >nul 2>nul
    if not errorlevel 1 (
        for /f "delims=" %%I in ('python -c "import sys; print(sys.executable)" 2^>nul') do set "PY_BIN=%%I"
    )
)

if not defined PY_BIN (
    py -3 -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)" >nul 2>nul
    if not errorlevel 1 (
        for /f "delims=" %%I in ('py -3 -c "import sys; print(sys.executable)" 2^>nul') do set "PY_BIN=%%I"
    )
)

if not defined PY_BIN (
    where uv >nul 2>nul
    if not errorlevel 1 (
        for /f "delims=" %%I in ('uv python find ">=3.11" 2^>nul') do (
            if not defined PY_BIN set "PY_BIN=%%I"
        )
    )
)

if not defined PY_BIN (
    for /d %%D in ("%APPDATA%\uv\python\cpython-3.1*" "%LOCALAPPDATA%\Programs\Python\Python31*") do (
        if not defined PY_BIN if exist "%%~fD\python.exe" (
            "%%~fD\python.exe" -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)" >nul 2>nul
            if not errorlevel 1 set "PY_BIN=%%~fD\python.exe"
        )
    )
)

if not defined PY_BIN (
    echo [Codex Orbit] Python 3.11+ not found. Install Python 3.11+ or run `uv python install 3.12`, or set PYTHON_BIN.
    exit /b 1
)

echo [Codex Orbit] Using Python: "%PY_BIN%"
"%PY_BIN%" "%SCRIPT_DIR%setup_plugin.py" %*
exit /b %ERRORLEVEL%
