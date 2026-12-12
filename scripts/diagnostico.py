# -*- coding: utf-8 -*-
import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ)  # vive en scripts/ pero corre desde la raiz del proyecto
"""Detector de causas: corre SOLO bug y cascada (o los escenarios que pidas) y escribe DIAGNOSTICO.md
con las llamadas completas del modelo, el diff real de los archivos y lo que dijo el verificador.

  python diagnostico.py                    -> bug,cascada, recorte ENCENDIDO y APAGADO, 1 vez cada uno (~$0.03)
  python diagnostico.py --veces 3          -> repite 3 veces cada condicion (para ver si es azar o es el recorte)
  python diagnostico.py --solo bug         -> solo ese escenario
  python diagnostico.py --si               -> sin cuenta regresiva
"""
import os, sys, time, glob, subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    a = sys.argv[1:]
    veces = int(a[a.index("--veces") + 1]) if "--veces" in a else 1
    solo = a[a.index("--solo") + 1] if "--solo" in a else "bug,cascada"
    out = os.path.join(ROOT, "benchmark_out", "diag_" + time.strftime("%Y%m%d_%H%M%S"))
    os.makedirs(out, exist_ok=True)
    print("Carpeta: %s\nEscenarios: %s | repeticiones por condicion: %d | costo aprox: $%.2f"
          % (out, solo, veces, 0.02 * veces * 2 * len(solo.split(","))))
    if "--si" not in a:
        for i in range(8, 0, -1):
            print("   empieza en %d... (Ctrl+C cancela)" % i, flush=True)
            time.sleep(1)
    partes = ["# DIAGNOSTICO\n"]
    for cond, val in (("apagado", "0"), ("encendido", "1")):
        for n in range(1, veces + 1):
            carpeta = os.path.join(out, "%s_%d" % (cond, n))
            os.makedirs(carpeta, exist_ok=True)
            env = dict(os.environ, SOVNODE_LEAN_BASE=val, PYTHONUTF8="1", PYTHONIOENCODING="utf-8",
                       SOVNODE_TRAZA_DIR=carpeta, SOVNODE_CALL_LOG=os.path.join(carpeta, "llamadas.jsonl"))
            print("\n>>> recorte %s, vuelta %d/%d" % (cond, n, veces), flush=True)
            r = subprocess.run([sys.executable, os.path.join("benchmarks", "regresion.py"), "--solo", solo, "--sin-reintento"], cwd=ROOT, env=env,
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
            for l in r.stdout.splitlines():
                if l.startswith("[") and "..." in l:
                    print("   " + l[:200])
            for f in sorted(glob.glob(os.path.join(carpeta, "diagnostico", "*.txt"))):
                partes.append("\n\n# ===== recorte %s, vuelta %d =====\n" % (cond, n))
                partes.append(open(f, encoding="utf-8").read())
    ruta = os.path.join(out, "DIAGNOSTICO.md")
    open(ruta, "w", encoding="utf-8").write("\n".join(partes))
    print("\nListo. Pasame este archivo:\n   %s" % ruta)


if __name__ == "__main__":
    main()
