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
py -3.12 --version >nul 2>&1
if errorlevel 1 goto try_python
echo Creating the Python 3.12 virtual environment...
py -3.12 -m venv ".venv"
if errorlevel 1 goto failed
goto install_dependencies

:try_python
python -c "import sys; sys.exit(0 if sys.version_info[:2] == (3, 12) else 1)" >nul 2>&1
if errorlevel 1 goto no_python
echo Creating the Python 3.12 virtual environment...
python -m venv ".venv"
if errorlevel 1 goto failed
goto install_dependencies

:check_environment
".venv\Scripts\python.exe" -c "import sys; sys.exit(0 if sys.version_info[:2] == (3, 12) else 1)" >nul 2>&1
if errorlevel 1 goto wrong_python
".venv\Scripts\python.exe" -c "import flask, sqlalchemy, psycopg, numpy, scipy, sklearn, joblib, requests, bs4, waitress" >nul 2>&1
if errorlevel 1 goto install_dependencies
goto run_application

:install_dependencies
echo Installing project dependencies. Internet access is required for this step...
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
echo Python 3.12 was not found. Install Python 3.12 with the Python launcher or add it to PATH.
goto failed

:wrong_python
echo The existing .venv must use Python 3.12. See the Windows setup instructions in README.md.
goto failed

:failed
echo Startup did not complete. Review the message above and the Windows section of README.md.
pause
exit /b 1
