@echo off
REM Saca de la carpeta de GitHub todo lo que NO debe subirse: benchmarks, regresion, tests, logs, memoria, indices,
REM __pycache__, respaldos y archivos sueltos. No borra para siempre: lo mueve a Escritorio\SovNode-quitados-FECHA.
REM La carpeta .git no se toca. Sirve tanto dentro de MonolitoPersonal como copiado dentro de la carpeta de GitHub.
chcp 65001 >nul
setlocal
REM el script SIEMPRE se toma de MonolitoPersonal (la copia de la carpeta de GitHub puede ser vieja)
set "SCRIPT=%USERPROFILE%\Desktop\MonolitoPersonal\preparar_github.py"
if not exist "%SCRIPT%" set "SCRIPT=%~dp0preparar_github.py"
REM que carpeta limpiar: la que arrastres encima; si no, esta misma (si el .bat esta en la de GitHub); si no, Escritorio\MonolitoPersonal-GitHub
set "CARPETA=%~1"
if "%CARPETA%"=="" if not exist "%~dp0SOVNODE_ESTADO_COMPLETO.md" set "CARPETA=%~dp0."
if "%CARPETA%"=="" set "CARPETA=%USERPROFILE%\Desktop\MonolitoPersonal-GitHub"
echo ============================================================
echo  Limpiar carpeta para GitHub
echo  %CARPETA%
echo ============================================================
python "%SCRIPT%" --limpiar "%CARPETA%" --simular
if errorlevel 2 goto fin
echo.
choice /C SN /M "Sacar esos archivos de la carpeta"
if errorlevel 2 goto fin
python "%SCRIPT%" --limpiar "%CARPETA%"
:fin
echo.
pause
