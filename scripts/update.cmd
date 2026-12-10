@echo off
setlocal EnableExtensions DisableDelayedExpansion

set "SCRIPT_DIR=%~dp0"
set "REPO_ROOT=%SCRIPT_DIR%.."

pushd "%REPO_ROOT%" >nul
if errorlevel 1 exit /b 1

echo [Codex Orbit] Pulling latest changes from origin...
git pull --ff-only
if errorlevel 1 (
    popd >nul
    echo [Codex Orbit] git pull failed. Resolve local changes or merge conflicts first.
    exit /b 1
)

popd >nul
call "%SCRIPT_DIR%install.cmd" %*
exit /b %ERRORLEVEL%
