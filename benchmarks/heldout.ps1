# Mide los 10 pedidos NUEVOS (HELDOUT.md) sin carril y con carril. Un solo intento por pedido (sin reintento) para que la medida sea limpia.
# Uso: .\heldout.ps1        Costo esperado: unos centavos (cada pedido ~0.1-0.8 centavos por modo).
$nombres = "heldout_01_calculadora,heldout_02_plataformas,heldout_03_dibujo,heldout_04_barberia,heldout_05_laberinto3d,heldout_06_tareas,heldout_07_memoria,heldout_08_gravedad,heldout_09_adivina,heldout_10_gastos"
$fecha = Get-Date -Format "yyyyMMdd_HHmmss"
$salida = "benchmark_out\heldout_$fecha.txt"
New-Item -ItemType Directory -Force -Path benchmark_out | Out-Null
"########## A. Carril de proyecto APAGADO (como la app normal hoy) ##########" | Tee-Object -FilePath $salida -Append
$env:SOVNODE_PROJECT_LANE = "0"
python benchmarks\regresion.py --solo $nombres --sin-reintento 2>&1 | Tee-Object -FilePath $salida -Append
"`n########## B. Carril de proyecto ENCENDIDO ##########" | Tee-Object -FilePath $salida -Append
$env:SOVNODE_PROJECT_LANE = "1"
python benchmarks\regresion.py --solo $nombres --sin-reintento 2>&1 | Tee-Object -FilePath $salida -Append
"`nListo. Salida en $salida . Los juegos/paginas estan en benchmark_out\heldout\ (carpetas con hora). Rellena HELDOUT_HOJA.csv mirandolos." | Tee-Object -FilePath $salida -Append
