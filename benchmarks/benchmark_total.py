# -*- coding: utf-8 -*-
"""benchmark_total.py -- corre TODOS los benchmarks en una sola pasada y deja UN reporte para diagnosticar.

Que hace
  1. Corre regresion.py (29 escenarios) y bench_errores.py --vivo (13 escenarios en vivo) con el recorte de tokens
     APAGADO y ENCENDIDO (SOVNODE_LEAN_BASE=0 / 1).
  2. De cada accion guarda: el pedido, la respuesta, cada llamada a la API (tokens de entrada, salida, pensamiento,
     cache, segundos), los eventos internos (herramientas usadas, avisos) y la peticion exacta enviada al modelo.
  3. Escribe REPORTE.md y REPORTE.json en la carpeta de la corrida: tabla A/B, escenarios que fallan con su razon,
     y senales automaticas (bucle de herramientas, voseo, respuesta cortada, mas llamadas que la otra condicion...).

Uso (en PowerShell, con el entorno activado; cuesta unos $1.3 completo, ~$0.35 con --rapido):
    python benchmark_total.py                 # completo, apagado y encendido
    python benchmark_total.py --rapido        # solo un subconjunto barato (sin memlarga/memoria)
    python benchmark_total.py --solo-encendido    (o --solo-apagado)
    python benchmark_total.py --si            # no pregunta antes de gastar
    python benchmark_total.py --reporte-de benchmark_out\\total_20261120_120000   # regenerar el reporte SIN gastar

Limites (dichos de frente)
  * Cada condicion se corre UNA vez: el modelo no responde igual cada vez, asi que una diferencia chica de costo o un
    fallo suelto no prueban nada. El reporte lo marca como "variacion posible".
  * Las senales automaticas son reglas simples (palabras clave): ayudan a encontrar donde mirar, no son un veredicto.
"""
from __future__ import annotations
import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ)  # vive en benchmarks/ pero corre desde la raiz del proyecto

import json
import os
import re
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_BASE = os.path.join(ROOT, "benchmark_out")

RAPIDO_REGRESION = "editar,bug,leer,crear,multi,ciego,cascada,codigo_chat,concepto,saludo_es,saludo_en,explicar"
RAPIDO_ERRORES = "edit_vago_1,edit_vago_2,term_pip,term_bug_codigo,idioma_corto,contexto_tras_leer"
COSTO_COMPLETO = 1.3
COSTO_RAPIDO = 0.35

VOSEO_RE = re.compile(r"\b(ejecutá|probá|podés|tenés|sos|querés|hacé|fijate|mirá|decime|avisame|necesitás|pasá|usá|"
                      r"escribí|corré|instalá|abrí|creá|revisá|fijá|buscá|agregá|cambiá|guardá|corregí)\b", re.I)


# ----------------------------------------------------------------------------- correr
def _correr(cmd, env_extra, carpeta, nombre):
    os.makedirs(carpeta, exist_ok=True)
    env = dict(os.environ)
    env.update(env_extra)
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    env["SOVNODE_TRAZA_DIR"] = carpeta
    env["SOVNODE_CALL_LOG"] = os.path.join(carpeta, "llamadas.jsonl")
    consola = os.path.join(carpeta, "consola.txt")
    print("\n>>> %s  ->  %s" % (nombre, " ".join(cmd)), flush=True)
    t0 = time.time()
    with open(consola, "w", encoding="utf-8") as f:
        p = subprocess.Popen(cmd, cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             text=True, encoding="utf-8", errors="replace")
        for linea in p.stdout:
            f.write(linea)
            if linea.startswith("[") and "..." in linea or "RESUMEN" in linea or "Escenarios:" in linea or "FALLAN" in linea:
                print("   " + linea.rstrip()[:200], flush=True)
        p.wait()
    print("    terminado en %ds (codigo %s). Consola completa: %s" % (time.time() - t0, p.returncode, consola), flush=True)


def correr_todo(args):
    stamp = time.strftime("%Y%m%d_%H%M%S")
    out = os.path.join(OUT_BASE, "total_" + stamp)
    py = sys.executable
    rapido = "--rapido" in args
    # Desde el 20 nov 2026 el recorte es el modo normal: por defecto solo se mide ENCENDIDO.
    # --comparar mide tambien APAGADO; --solo-apagado mide solo apagado.
    conds = []
    if "--comparar" in args or "--solo-apagado" in args:
        conds.append(("apagado", "0"))
    if "--solo-apagado" not in args:
        conds.append(("encendido", "1"))
    est = (COSTO_RAPIDO if rapido else COSTO_COMPLETO) * len(conds) / 2.0
    print("Carpeta de la corrida: %s" % out)
    print("Condiciones: %s | modo: %s | costo estimado: ~$%.2f (aprox.; el limite de cada script sigue activo)"
          % (", ".join(c[0] for c in conds), "rapido" if rapido else "completo", est))
    if "--si" not in args:
        print("\n>>> EMPIEZA SOLO en 10 segundos (esto gasta dinero real). Ctrl+C para cancelar.", flush=True)
        for i in range(10, 0, -1):
            print("    %d..." % i, flush=True)
            time.sleep(1)
    for nombre, valor in conds:
        env = {"SOVNODE_LEAN_BASE": valor}
        cmd_r = [py, os.path.join("benchmarks", "regresion.py")] + (["--solo", RAPIDO_REGRESION] if rapido else [])
        cmd_e = [py, os.path.join("benchmarks", "bench_errores.py"), "--vivo"] + (["--solo", RAPIDO_ERRORES] if rapido else [])
        _correr(cmd_r, env, os.path.join(out, nombre, "regresion"), "regresion [recorte %s]" % nombre)
        _correr(cmd_e, env, os.path.join(out, nombre, "errores"), "bench_errores [recorte %s]" % nombre)
    return out


# ----------------------------------------------------------------------------- reporte
def _leer(path):
    try:
        return json.load(open(path, encoding="utf-8"))
    except Exception:
        return None


def _tok(llamadas):
    return (sum(int(x.get("in_tok") or 0) for x in llamadas), sum(int(x.get("visible_out_tok") or 0) for x in llamadas),
            sum(int(x.get("thinking_tok") or 0) for x in llamadas), sum(int(x.get("cache_read_tok") or 0) for x in llamadas))


def _cargar(out):
    """{condicion: {suite: {escenario: info}}} con info = datos del escenario + sus turnos (traza)."""
    datos = {}
    for cond in ("apagado", "encendido"):
        for suite in ("regresion", "errores"):
            d = _leer(os.path.join(out, cond, suite, "traza.json"))
            if not d:
                continue
            esc = d.get("escenarios", {})
            for n, e in esc.items():
                e["turnos"] = [t for t in d.get("traza", []) if t.get("escenario") == n]
                # ultimo intento (el que cuenta para ok/why)
                if e["turnos"]:
                    ult = max(t["intento"] for t in e["turnos"])
                    e["turnos_ult"] = [t for t in e["turnos"] if t["intento"] == ult]
                else:
                    e["turnos_ult"] = []
                e["suite"] = suite
                e["modelo"] = d.get("modelo")
            datos.setdefault(cond, {})[suite] = esc
    return datos


def _senales(n, e, otra):
    s = []
    turnos = e.get("turnos_ult", [])
    last = turnos[-1] if turnos else {}
    resp = (e.get("respuesta_final") or last.get("respuesta") or "")
    ev = " ".join(" ".join(t.get("eventos", [])) for t in turnos)
    # Solo TOOL_CALL_START: cada llamada real aparece una vez (antes se contaba 3 veces)
    herramientas = re.findall(r"TOOL_CALL_START: \{'tool': '(?:default_api)?(\w+?)'", ev)
    cnt = {}
    for h in herramientas:
        cnt[h] = cnt.get(h, 0) + 1
    for h, c in cnt.items():
        if c >= 4:
            s.append("la herramienta %s aparece %d veces (posible bucle)" % (h, c))
    if e.get("area") == "errores" and n.startswith("term_") and n != "term_bug_codigo" and ("write_file" in cnt or "edit_file" in cnt):
        s.append("uso write_file/edit_file en un turno de terminal pegada")
    if VOSEO_RE.search(resp):
        s.append("la respuesta usa voseo: %r" % VOSEO_RE.search(resp).group(0))
    if resp.strip() and not re.search(r"[.!?:)`\]}\"'»*]\s*$", resp.strip()):
        s.append("la respuesta parece cortada a media frase")
    if "[ERROR]" in resp:
        s.append("aparece [ERROR] en la respuesta")
    if "write_file" in resp and "veces seguidas" in resp:
        s.append("mensaje interno de bucle visible para el usuario")
    if otra and otra.get("calls") and e.get("calls", 0) >= 2 * otra["calls"] and e["calls"] - otra["calls"] >= 2:
        s.append("hizo %d llamadas contra %d en la otra condicion (variacion posible)" % (e["calls"], otra["calls"]))
    if e.get("inestable"):
        s.append("fallo al primer intento y paso al reintentar")
    return s


def _tabla_llamadas(llamadas):
    if not llamadas:
        return ["(sin llamadas registradas)"]
    out = ["| # | tipo | entrada | salida | pensamiento | cache | s | termino |", "|---|---|---|---|---|---|---|---|"]
    for i, x in enumerate(llamadas, 1):
        out.append("| %d | %s | %s | %s | %s | %s | %s | %s |" % (
            i, x.get("label"), x.get("in_tok"), x.get("visible_out_tok"), x.get("thinking_tok"), x.get("cache_read_tok"),
            x.get("seconds"), x.get("finish_reason") or x.get("done_reason") or ""))
    return out


def reporte(out):
    datos = _cargar(out)
    if not datos:
        print("No encontre ningun traza.json en %s (¿la corrida termino?)." % out)
        return None
    L = ["# Reporte de benchmark total", "", "Carpeta: `%s`" % out, ""]
    modelo = next((e.get("modelo") for c in datos.values() for s in c.values() for e in s.values()), "?")
    L.append("Modelo: %s. Cada condicion se corrio una sola vez: diferencias chicas pueden ser variacion del modelo." % modelo)
    L.append("")

    # ---- resumen por condicion
    L += ["## Resumen A/B", "", "| condicion | escenarios | correctos | llamadas | entrada | salida | pensamiento | cache | costo |",
          "|---|---|---|---|---|---|---|---|---|"]
    tot = {}
    for cond, suites in datos.items():
        n = ok = ll = ti = to = th = ca = 0
        cost = 0.0
        for suite, esc in suites.items():
            for nm, e in esc.items():
                n += 1
                ok += 1 if e.get("ok") else 0
                ll += e.get("calls", 0)
                cost += e.get("cost", 0)
                a, b, c, d = _tok([x for t in e["turnos"] for x in t["llamadas"]])
                ti += a; to += b; th += c; ca += d
        tot[cond] = dict(n=n, ok=ok, ll=ll, ti=ti, cost=cost)
        L.append("| recorte %s | %d | %d | %d | %d | %d | %d | %d | $%.4f |" % (cond, n, ok, ll, ti, to, th, ca, cost))
    if len(tot) == 2 and tot["apagado"]["ll"] and tot["encendido"]["ll"]:
        a, b = tot["apagado"], tot["encendido"]
        L += ["", "- Entrada media por llamada: %d (apagado) -> %d (encendido), cambio %+.1f%%." % (
            a["ti"] // max(1, a["ll"]), b["ti"] // max(1, b["ll"]),
            100.0 * (b["ti"] / b["ll"] - a["ti"] / a["ll"]) / (a["ti"] / a["ll"])),
              "- Costo total: $%.4f -> $%.4f (%+.1f%%). Ese cambio mezcla el recorte por llamada con diferencias en el numero de "
              "llamadas que hizo el modelo; la entrada media por llamada es la cifra mas fiable del recorte." % (
                  a["cost"], b["cost"], 100.0 * (b["cost"] - a["cost"]) / max(1e-9, a["cost"]))]
    L.append("")

    # ---- tabla por escenario
    L += ["## Por escenario", "", "| escenario | apagado | llamadas | entrada | costo | encendido | llamadas | entrada | costo |",
          "|---|---|---|---|---|---|---|---|---|"]
    nombres = []
    for cond in datos:
        for s in datos[cond].values():
            for n in s:
                if n not in nombres:
                    nombres.append(n)

    def _fila(e):
        if not e:
            return ["-", "-", "-", "-"]
        a, _, _, _ = _tok([x for t in e["turnos"] for x in t["llamadas"]])
        return ["OK" if e["ok"] else "FALLA", str(e["calls"]), str(a), "$%.4f" % e["cost"]]

    def _get(cond, n):
        for s in datos.get(cond, {}).values():
            if n in s:
                return s[n]
        return None
    for n in nombres:
        L.append("| %s | %s |" % (n, " | ".join(_fila(_get("apagado", n)) + _fila(_get("encendido", n)))))
    L.append("")

    # ---- senales + fallos
    L += ["## Que mirar (senales automaticas y fallos)", ""]
    hay = False
    for n in nombres:
        for cond in ("apagado", "encendido"):
            e = _get(cond, n)
            if not e:
                continue
            otra = _get("encendido" if cond == "apagado" else "apagado", n)
            sen = _senales(n, e, otra)
            if e.get("ok") and not sen:
                continue
            hay = True
            L.append("### %s (recorte %s) -- %s" % (n, cond, "OK con senales" if e["ok"] else "FALLA"))
            L.append("")
            L.append("- Razon del verificador: %s" % e.get("why"))
            for s_ in sen:
                L.append("- Senal: " + s_)
            ult = e.get("turnos_ult", [])
            for i, t in enumerate(ult, 1):
                L.append("")
                L.append("**Turno %d (intento %d)** pedido: `%s`" % (i, t["intento"], t["pedido"][:300].replace("`", "'").replace("\n", " ")))
                L += [""] + _tabla_llamadas(t["llamadas"])
                if t.get("avisos_canal"):
                    L.append("")
                    L.append("Avisos por canal de error: " + " | ".join(t["avisos_canal"]))
                evs = [x for x in t.get("eventos", []) if x.startswith(("TOOL", "LOG: [", "ERROR"))][:14]
                if evs:
                    L.append("")
                    L.append("Eventos clave:")
                    L += ["- " + x[:230] for x in evs]
                L.append("")
                L.append("Respuesta (recortada): " + t["respuesta"][:700].replace("\n", " ") if t.get("respuesta") else "Respuesta: (vacia)")
            carp = os.path.join(out, cond, e["suite"], "peticiones", "%s_intento%d" % (n, max([t["intento"] for t in ult] or [1])))
            L += ["", "Peticiones exactas enviadas al modelo: `%s`" % os.path.relpath(carp, ROOT), ""]
    if not hay:
        L.append("Ningun escenario con fallos ni senales.")
    open(os.path.join(out, "REPORTE.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    json.dump(dict(totales=tot), open(os.path.join(out, "REPORTE.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("\nREPORTE: %s" % os.path.join(out, "REPORTE.md"))
    return out


def main():
    args = sys.argv[1:]
    if "--reporte-de" in args:
        carp = args[args.index("--reporte-de") + 1]
        carp = carp if os.path.isabs(carp) else os.path.join(ROOT, carp)
        reporte(carp)
        return 0
    out = correr_todo(args)
    reporte(out)
    print("\nListo. Pasame el archivo REPORTE.md de esa carpeta (o dime la carpeta) y lo reviso.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
