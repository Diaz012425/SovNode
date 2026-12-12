# Corre TODO el control de calidad con el carril de proyecto ENCENDIDO y guarda la salida en un archivo.
# Uso (en esta carpeta, PowerShell):  .\calidad_todo.ps1
# Gasto esperado: unos centavos a pocos dolares (cada herramienta respeta su propio limite; regresion.py: $0.80).
$env:SOVNODE_PROJECT_LANE = "1"
$fecha = Get-Date -Format "yyyyMMdd_HHmmss"
$salida = "benchmark_out\calidad_todo_$fecha.txt"
New-Item -ItemType Directory -Force -Path benchmark_out | Out-Null
function Paso($titulo, $cmd) {
    "`n########## $titulo ##########" | Tee-Object -FilePath $salida -Append
    Invoke-Expression $cmd 2>&1 | Tee-Object -FilePath $salida -Append
}
Paso "1. Pruebas offline (cuestan 0)" "python tests\test_aduana.py; python tests\test_guardas.py; python tests\test_proyecto.py; python tests\test_flags.py"
Paso "2. Regresion completa contra la linea base (chat, archivos, memoria, seguridad, juegos, web)" "python benchmarks\regresion.py --todo"
Paso "3. Proyectos grandes (3 escenarios, carril encendido)" "python benchmarks\regresion.py --solo proyecto_poker3d,proyecto_ajedrez,proyecto_rpg"
Paso "4. 30 ejercicios tipo Aider por el camino completo de SovNode" "python benchmarks\poly_bench.py --n 30 --si"
"`n########## Registro del carril ##########" | Tee-Object -FilePath $salida -Append
Get-Content logs\proyecto_carril.txt -Tail 30 | Tee-Object -FilePath $salida -Append
"`nListo. Salida completa en $salida. Pasa ese archivo (o su final) para anotarlo en SOVNODE_ESTADO_COMPLETO.md" | Tee-Object -FilePath $salida -Append
