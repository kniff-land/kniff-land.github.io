@echo off
REM Scorciatoia per:  .venv\Scripts\python -m bollette ...
set "PYTHONPATH=%~dp0"
"%~dp0.venv\Scripts\python" -m bollette --cartella "%~dp0." %*
