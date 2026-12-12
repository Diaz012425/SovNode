# Mide el arreglo de paginas web con 4 pedidos NUEVOS (heldout2_*), sin carril y con carril, un intento cada uno.
$nombres = "heldout2_01_cafeteria,heldout2_02_fotografia,heldout2_03_kanban,heldout2_04_propinas"
$fecha = Get-Date -Format "yyyyMMdd_HHmmss"
$salida = "benchmark_out\heldout2_$fecha.txt"
"########## A. Carril APAGADO ##########" | Tee-Object -FilePath $salida -Append
$env:SOVNODE_PROJECT_LANE = "0"
python benchmarks\regresion.py --solo $nombres --sin-reintento 2>&1 | Tee-Object -FilePath $salida -Append
"`n########## B. Carril ENCENDIDO ##########" | Tee-Object -FilePath $salida -Append
$env:SOVNODE_PROJECT_LANE = "1"
python benchmarks\regresion.py --solo $nombres --sin-reintento 2>&1 | Tee-Object -FilePath $salida -Append
"`nListo. Salida en $salida . Abre los .html de benchmark_out\heldout\ con doble clic." | Tee-Object -FilePath $salida -Append
