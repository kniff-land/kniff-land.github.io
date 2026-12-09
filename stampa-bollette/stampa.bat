@echo off
REM Lancia il programma di stampa:  stampa genera --flusso C:\percorso\FAT_GPL_...
set "PYTHONPATH=%~dp0"
call "%~dp0.venv\Scripts\activate.bat"
python -m bollette --cartella "%~dp0." %*
