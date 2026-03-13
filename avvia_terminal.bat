@echo off
:: FDA Terminal Web UI - Script di avvio per Windows
:: Copia questo file in C:\Over4Funv2\Over4Fun_22_Dec_2025\ e avvialo

echo ============================================
echo  FDA Terminal Web UI
echo ============================================
echo.

:: Installa dipendenze se necessario
echo [1/3] Controllo dipendenze Python...
pip show websockets >nul 2>&1
if errorlevel 1 (
    echo Installazione websockets...
    pip install websockets
)

pip show pywinpty >nul 2>&1
if errorlevel 1 (
    echo Installazione pywinpty (Windows terminal)...
    pip install pywinpty
)

echo.
echo [2/3] Avvio server WebSocket sulla porta 8765...
start "FDA Terminal Server" /min python terminal_server.py

:: Aspetta che il server si avvii
timeout /t 2 /nobreak >nul

echo.
echo [3/3] Apertura browser...
start terminal.html

echo.
echo ============================================
echo  Server avviato!
echo  Browser aperto su terminal.html
echo  Clicca "Connetti" nel browser (ws://localhost:8765)
echo ============================================
echo.
echo Premi un tasto per terminare il server...
pause >nul

:: Termina il server
taskkill /fi "WINDOWTITLE eq FDA Terminal Server*" /f >nul 2>&1
echo Server terminato.
