@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ===== Guardar una version de SovNode en Git =====
git --version >nul 2>&1
if errorlevel 1 (
  echo Git no esta instalado. Instala "Git for Windows" desde git-scm.com y vuelve a abrir este archivo.
  pause
  exit /b 1
)
echo.
echo 1/4 Buscando claves escritas en los archivos...
python revisar_claves_git.py
if errorlevel 1 (
  echo.
  echo NO se guardo nada. Arregla lo de arriba y vuelve a ejecutar.
  pause
  exit /b 1
)
echo.
if not exist ".git" (
  echo 2/4 Creando el repositorio Git por primera vez...
  git init -b main
) else (
  echo 2/4 Repositorio Git ya existe.
)
git config user.name >nul 2>&1
if errorlevel 1 (
  echo.
  echo Falta tu nombre en Git. Ejecuta estas dos lineas una vez, con tus datos, y vuelve a abrir este archivo:
  echo   git config --global user.name "Tu nombre"
  echo   git config --global user.email "tu@correo.com"
  pause
  exit /b 1
)
echo.
echo 3/4 Preparando los archivos...
git add -A
echo.
set "MSG="
set /p MSG=4/4 Escribe una descripcion corta de esta version (Enter = "Version guardada"): 
if "%MSG%"=="" set "MSG=Version guardada"
git commit -m "%MSG%"
echo.
git log --oneline -3
echo.
echo Listo. Para volver a un archivo anterior: git log --oneline y luego git checkout NUMERO -- ruta\archivo
pause
