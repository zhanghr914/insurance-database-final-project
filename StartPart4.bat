@echo off
setlocal
cd /d "%~dp0"
if errorlevel 1 goto failed
if exist "insurance-final-project\scripts\start_local.py" goto packaged_project
goto project_ready

:packaged_project
cd /d "%~dp0insurance-final-project"
if errorlevel 1 goto failed

:project_ready
if not exist "scripts\start_local.py" goto no_project
if not exist "requirements.txt" goto no_project
set "PYTHONDONTWRITEBYTECODE=1"
where docker >nul 2>&1
if errorlevel 1 goto no_docker
docker info >nul 2>&1
if errorlevel 1 goto docker_stopped
if exist ".venv\Scripts\python.exe" goto check_environment
if defined P4_PYTHON goto create_from_override
for %%V in (3.15 3.14 3.13 3.12 3.11) do (
  py -%%V "scripts\start_local.py" --check-python >nul 2>&1
  if not errorlevel 1 (
    set "P4_VERSION=%%V"
    goto create_from_py
  )
)
for %%P in (python python3) do (
  %%P "scripts\start_local.py" --check-python >nul 2>&1
  if not errorlevel 1 (
    set "P4_COMMAND=%%P"
    goto create_from_path
  )
)
goto no_python

:create_from_override
"%P4_PYTHON%" "scripts\start_local.py" --check-python
if errorlevel 1 goto wrong_python
"%P4_PYTHON%" -m venv ".venv"
if errorlevel 1 goto failed
goto install_dependencies

:create_from_py
echo Creating a Python %P4_VERSION% virtual environment...
py -%P4_VERSION% -m venv ".venv"
if errorlevel 1 goto failed
goto install_dependencies

:create_from_path
%P4_COMMAND% -m venv ".venv"
if errorlevel 1 goto failed
goto install_dependencies

:check_environment
".venv\Scripts\python.exe" "scripts\start_local.py" --check-python
if errorlevel 1 goto wrong_python
".venv\Scripts\python.exe" "scripts\start_local.py" --check-environment
if errorlevel 1 goto install_dependencies
goto run_application

:install_dependencies
echo Installing the requirements for this Python version. Internet access is required...
".venv\Scripts\python.exe" -m pip install -r "requirements.txt"
if errorlevel 1 goto failed

:run_application
echo Starting the local database, installer, web server and background worker...
echo Open http://127.0.0.1:5084 after startup. Keep this window open.
echo Press Ctrl+C to stop the application. The database is retained.
".venv\Scripts\python.exe" "scripts\start_local.py"
if errorlevel 1 goto failed
exit /b 0

:no_project
echo Keep this launcher beside the insurance-final-project folder, or in the GitHub repository root.
goto failed

:no_docker
echo Docker Desktop was not found. Install it, then reopen this script.
goto failed

:docker_stopped
echo Start Docker Desktop in Linux containers mode, then reopen this script.
goto failed

:no_python
echo Install ordinary CPython 3.11, 3.12, 3.13, 3.14 or 3.15, then retry. See README.md.
goto failed

:wrong_python
echo Use a supported ordinary CPython 3.11-3.15 environment. Rename an unsupported .venv before creating a new one.
goto failed

:failed
echo Startup did not complete. Review the message above and README.md.
pause
exit /b 1
