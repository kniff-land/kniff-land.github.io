@echo off
REM Installazione (una sola volta). Serve Python 3.10 o superiore.
REM Se Windows blocca questo file, segui invece i comandi a mano del README.
cd /d "%~dp0"
py -m venv .venv || goto errore
.venv\Scripts\python -m pip install -r requirements.txt || goto errore
echo.
echo Installazione completata.
pause
exit /b 0
:errore
echo Installazione NON riuscita: controlla che Python sia installato.
pause
exit /b 1
