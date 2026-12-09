@echo off
REM Installazione (una sola volta). Serve Python 3.10 o superiore.
cd /d "%~dp0"
python -m venv .venv || goto errore
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt || goto errore
python -m playwright install chromium || goto errore
echo.
echo Installazione completata. Prova con:
echo   stampa anteprima --flusso esempi\FAT_GPL_ESEMPIO --numero 05058713
pause
exit /b 0
:errore
echo Installazione NON riuscita: controlla che Python sia installato e nel PATH.
pause
exit /b 1
