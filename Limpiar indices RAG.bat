@echo off
setlocal enabledelayedexpansion
chcp 65001 >nul
cd /d "%~dp0"
echo ================================================
echo  Limpiar indices RAG de SovNode
echo ================================================
echo Esto mueve a una carpeta de respaldo los archivos .faiss y .meta.json
echo (se regeneran solos al reindexar) y vacia SOLO la tabla semantic_cache.
echo NO borra el resto de la memoria (sovnode_memory.db).
echo.
echo IMPORTANTE: cierra SovNode antes de continuar.
echo.
set /p OK=Escribe SI para continuar: 
if /i not "%OK%"=="SI" (
  echo Cancelado.
  pause
  exit /b
)

for /f %%i in ('powershell -NoProfile -Command "Get-Date -Format yyyyMMdd_HHmmss"') do set TS=%%i
set BK=_backups\rag_limpieza_%TS%
mkdir "%BK%" 2>nul

set COUNT=0
for %%D in ("." "src\core") do (
  for %%F in ("%%~D\*_vector_index.faiss" "%%~D\*_vector_index.meta.json") do (
    if exist "%%~F" (
      set "DEST=%BK%\%%~D"
      if not exist "!DEST!" mkdir "!DEST!"
      move /y "%%~F" "!DEST!\" >nul
      echo   movido: %%~F
      set /a COUNT+=1
    )
  )
)
echo.
echo Archivos de indice movidos: %COUNT%  (respaldo en %BK%)
echo.
echo Limpiando semantic_cache...
python sovnode_patch\clear_semantic_cache.py
echo.
echo Listo. Abre SovNode: reindexara con el modelo actual.
echo Si algo sale mal, copia los archivos desde %BK% de vuelta.
pause
