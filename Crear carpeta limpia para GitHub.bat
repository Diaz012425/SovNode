@echo off
REM 5-dic-2026: ahora la copia limpia la hace preparar_github.py (lista de permitidos + revision de claves).
REM El .bat viejo quedo como "Crear carpeta limpia para GitHub.bat.bak_pre_python".
cd /d "%~dp0"
echo ============================================================
echo  Copia limpia de SovNode para GitHub
echo  Destino: %USERPROFILE%\Desktop\MonolitoPersonal-GitHub
echo ============================================================
python preparar_github.py
echo.
pause
