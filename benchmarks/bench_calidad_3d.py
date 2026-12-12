import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ)  # vive en benchmarks/ pero corre desde la raiz del proyecto
"""Benchmark de CALIDAD de modelos 3D (no solo 'si la pagina corre'): piezas flotando, piezas duplicadas, simetria, proporciones, errores.
Uso (PowerShell, en esta carpeta):
    python bench_calidad_3d.py                      # todos los pedidos, 3 corridas cada uno (~18 llamadas a Haiku, unos centavos)
    python bench_calidad_3d.py --n 1 --solo tanque  # una prueba rapida
    python bench_calidad_3d.py --medir carpeta      # NO llama al modelo: vuelve a medir los .html de una corrida anterior
Usa la MISMA clave que ya guardaste en SovNode (la lee de los ajustes; nunca se imprime ni se guarda). Define ANTHROPIC_API_KEY para usar otra.
Las piezas flotando se miden ANTES de la gravedad reparadora de la libreria (se apaga con un interruptor solo para medir),
para ver cuanto mejora Haiku de verdad y no lo que la reparacion tapa. Lo que se ve bonito o realista NO se mide aqui: mira la captura de cada corrida.
IMPORTANTE: los pesos de la nota (abajo, en PESOS) los elegi yo para comparar versiones entre si; no son una verdad cientifica."""
import os, sys, re, json, time, subprocess, urllib.request, argparse

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(AQUI, "src", "core"))
import project_lane as PL

MODELO = os.environ.get("SOVNODE_MODELO_BENCH", "claude-haiku-5-5")
PEDIDOS = {
    "tanque": "Hazme en una pagina un modelo 3D realista de un tanque de guerra, que se pueda girar con el mouse.",
    "nave": "Hazme en una pagina un modelo 3D realista de una nave espacial, que se pueda girar con el mouse.",
    "jet": "Hazme en una pagina un modelo 3D realista de un avion de combate (jet), que se pueda girar con el mouse.",
    "auto": "Hazme en una pagina un modelo 3D realista de un auto deportivo, que se pueda girar con el mouse.",
    "helicoptero": "Hazme en una pagina un modelo 3D realista de un helicoptero, que se pueda girar con el mouse.",
}
PESOS = {"error_ejecucion": 40, "por_suelta": 6, "tope_sueltas": 24, "por_alerta_cuerpo": 5, "tope_cuerpo": 10, "flota_leve": 2, "flota_media": 4, "flota_grave": 8, "tope_flotantes": 36, "por_duplicado": 12, "tope_duplicados": 24,
         "asimetria_umbral": 0.15, "tope_asimetria": 20, "pocas_piezas": 25, "pen_pocas_piezas": 10, "por_alerta_proporcion": 5, "tope_proporciones": 15}


def _clave():
    k = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    if k:
        return k
    try:
        try:
            from PyQt6.QtCore import QSettings
        except Exception:
            from PySide6.QtCore import QSettings
        st = QSettings("SovNode", "SovNode")
        return (st.value("cloud/api_key_anthropic", "", type=str) or st.value("cloud/api_key", "", type=str) or "").strip()
    except Exception:
        return ""


def llamar(key, sistema, usuario, usado):
    body = json.dumps({"model": MODELO, "max_tokens": 16000, "system": sistema, "messages": [{"role": "user", "content": usuario}]}).encode()
    req = urllib.request.Request("https://api.anthropic.com/v1/messages", data=body, headers={
        "x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=240) as r:
        d = json.loads(r.read())
    u = d.get("usage", {}); usado["in"] += u.get("input_tokens", 0); usado["out"] += u.get("output_tokens", 0)
    return "".join(b.get("text", "") for b in d.get("content", []))


def preparar_html(texto, pedido):
    _, arch = PL.parsear(texto)
    html = next((v for k, v in arch.items() if k.lower().endswith((".html", ".htm"))), None)
    if not html:
        return None
    html = PL.inyectar_s3d(html)
    flag = "<script>window.__S3D_SIN_REPARAR=true;</script>"   # solo para medir: apaga la gravedad reparadora
    return re.sub(r"(<head[^>]*>)", r"\1" + flag, html, count=1, flags=re.I) if re.search(r"<head[^>]*>", html, re.I) else flag + html


def medir_pagina(ruta, png):
    env = dict(os.environ)
    try:
        r = subprocess.run([sys.executable, os.path.join(AQUI, "src", "core", "revisor_pagina.py"), ruta, "--segundos", "5", "--captura", png],
                           capture_output=True, text=True, timeout=90, env=env)
        linea = [l for l in r.stdout.strip().splitlines() if l.startswith("{")][-1]
        return json.loads(linea)
    except Exception as e:
        return {"ok": None, "motivo": repr(e)}


def nota(res, pedido):
    """Devuelve (nota 0-100 o None si no se pudo medir, desglose)."""
    if res.get("ok") is None or not res.get("calidad"):
        return None, {"sin_medir": res.get("motivo", "no se pudo medir (sin QtWebEngine/WebGL o la pagina no usa S3D)")}
    c = res["calidad"]; d = {}; n = 100
    if res.get("ok") is False:
        d["error_ejecucion"] = -PESOS["error_ejecucion"]; n -= PESOS["error_ejecucion"]
    # cada pieza flotando cuenta segun QUE TAN grande es el hueco respecto al tamano del modelo: <3% = leve, <8% = medio, mas = grave
    G = float(c.get("tamano") or 0) or 1.0
    p = 0
    for m in (c.get("flotantesDetalle") or []):
        r = float(m.get("bajo", 0)) / G
        p += PESOS["flota_leve"] if r < 0.03 else (PESOS["flota_media"] if r < 0.08 else PESOS["flota_grave"])
    if not c.get("flotantesDetalle") and c.get("flotantes"):
        p = PESOS["flota_media"] * int(c["flotantes"])
    p = min(PESOS["tope_flotantes"], p); d["flotantes(%d)" % c.get("flotantes", 0)] = -p; n -= p
    p = min(PESOS["tope_duplicados"], PESOS["por_duplicado"] * int(c.get("duplicados", 0))); d["duplicados(%d)" % c.get("duplicados", 0)] = -p; n -= p
    a = c.get("asimetria")
    if a is not None and a > PESOS["asimetria_umbral"]:
        p = min(PESOS["tope_asimetria"], int((a - PESOS["asimetria_umbral"]) * 100)); d["asimetria(%.2f)" % a] = -p; n -= p
    su = int(c.get("sueltas") or 0)
    if su:
        p = min(PESOS["tope_sueltas"], PESOS["por_suelta"] * su); d["sueltas(%d)" % su] = -p; n -= p
    try:
        ac = PL.alertas_cuerpo(pedido, c.get("cuerpo")) or []
    except Exception:
        ac = []
    if ac:
        p = min(PESOS["tope_cuerpo"], PESOS["por_alerta_cuerpo"] * len(ac)); d["cuerpo(%d)" % len(ac)] = -p; n -= p
    if c.get("piezas", 0) < PESOS["pocas_piezas"]:
        d["pocas_piezas(%d)" % c.get("piezas", 0)] = -PESOS["pen_pocas_piezas"]; n -= PESOS["pen_pocas_piezas"]
    try:
        al = PL.alertas_proporciones(pedido, res.get("medidas")) or []
    except Exception:
        al = []
    p = min(PESOS["tope_proporciones"], PESOS["por_alerta_proporcion"] * len(al))
    if al:
        d["proporciones(%d)" % len(al)] = -p; n -= p
    return max(0, n), d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=3); ap.add_argument("--solo", default=""); ap.add_argument("--medir", default="")
    a = ap.parse_args()
    salida = os.path.join(AQUI, "benchmark_calidad_out"); os.makedirs(salida, exist_ok=True)
    corrida = os.path.join(salida, time.strftime("%Y%m%d_%H%M%S")); os.makedirs(corrida)
    usado = {"in": 0, "out": 0}; filas = []
    if a.medir:   # re-medir sin llamar al modelo
        for f in sorted(os.listdir(a.medir)):
            if f.endswith(".html") and not f.endswith("_medido.html"):
                clave = f.split("_")[0]
                png = os.path.join(corrida, f.replace(".html", ".png"))
                res = medir_pagina(os.path.join(a.medir, f), png)
                filas.append((clave, f, res))
    else:
        key = _clave()
        if not key:
            sys.exit("No encontre la clave de Anthropic guardada en SovNode (panel Motor). Guardala ahi, o define ANTHROPIC_API_KEY.")
        claves = [k.strip() for k in a.solo.split(",") if k.strip()] or list(PEDIDOS)
        for clave in claves:
            ped = PEDIDOS[clave]
            sistema = PL.SYSTEM_WEB_ES + PL.pista_3d_html(ped, "index.html")
            for i in range(a.n):
                f = "%s_%d.html" % (clave, i + 1); ruta = os.path.join(corrida, f)
                print("-> %s (corrida %d/%d)..." % (clave, i + 1, a.n), flush=True)
                try:
                    txt = llamar(key, sistema, ped, usado)
                except Exception as e:
                    print("   fallo la llamada:", type(e).__name__); continue
                html = preparar_html(txt, ped)
                if not html:
                    print("   el modelo no devolvio un .html"); filas.append((clave, f, {"ok": None, "motivo": "sin html"})); continue
                open(ruta, "w", encoding="utf-8").write(html)
                filas.append((clave, f, medir_pagina(ruta, ruta.replace(".html", ".png"))))
    por = {}; todo = []
    for clave, f, res in filas:
        n, d = nota(res, PEDIDOS.get(clave, ""))
        c = res.get("calidad") or {}
        print("%-12s nota=%s  %s" % (f, "?" if n is None else n, json.dumps(d, ensure_ascii=False)))
        todo.append({"archivo": f, "pedido": clave, "nota": n, "desglose": d, "calidad": c, "ok": res.get("ok")})
        if n is not None:
            por.setdefault(clave, []).append(n)
    print("\n==== RESUMEN (promedio por pedido; 'sin medir' no cuenta) ====")
    medias = {}
    for clave, ns in por.items():
        medias[clave] = round(sum(ns) / len(ns), 1); print("%-8s promedio %.1f  (%d corridas: %s)" % (clave, medias[clave], len(ns), ns))
    if medias:
        print("GENERAL: %.1f" % (sum(medias.values()) / len(medias)))
    sin = sum(1 for t in todo if t["nota"] is None)
    if sin:
        print("OJO: %d corrida(s) sin medir (no cuentan en el promedio): mira el motivo arriba." % sin)
    if usado["in"] or usado["out"]:
        print("tokens usados: %d de entrada, %d de salida (costo exacto: multiplica por el precio de Haiku de tu consola)" % (usado["in"], usado["out"]))
    json.dump({"modelo": MODELO, "pesos": PESOS, "medias": medias, "corridas": todo, "tokens": usado},
              open(os.path.join(corrida, "resultados.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    previos = sorted(d for d in os.listdir(salida) if os.path.isfile(os.path.join(salida, d, "resultados.json")) and os.path.join(salida, d) != corrida)
    if previos and medias:
        try:
            ant = json.load(open(os.path.join(salida, previos[-1], "resultados.json"), encoding="utf-8")).get("medias", {})
            print("\nCambio contra la corrida anterior (%s):" % previos[-1])
            for k, v in medias.items():
                if k in ant:
                    print("  %-8s %+.1f" % (k, v - ant[k]))
        except Exception:
            pass
    print("\nResultados y capturas en:", corrida)


if __name__ == "__main__":
    main()
