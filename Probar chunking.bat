@echo off
cd /d "%~dp0"
echo Corriendo 3 pruebas (tarda unos minutos, no gasta dinero)...
set CHUNKER=
python sovnode_patch\bench_chunk_v3.py > sovnode_patch\chunk_actual.txt 2>&1
set CHUNKER=method
python sovnode_patch\bench_chunk_v3.py > sovnode_patch\chunk_method.txt 2>&1
set CHUNKER=method_c
python sovnode_patch\bench_chunk_v3.py > sovnode_patch\chunk_method_c.txt 2>&1
set CHUNKER=
python sovnode_patch\compare_chunk.py
pause
