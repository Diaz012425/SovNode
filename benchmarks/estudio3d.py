import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ)  # vive en benchmarks/ pero corre desde la raiz del proyecto
"""ESTUDIO 3D -- motor POR ETAPAS (todavia sin interfaz). En vez de una llamada que escribe todo de una vez, el modelo construye
el mismo archivo en 5 etapas cortas, y entre etapa y etapa Python lo abre escondido, saca la hoja de 4 vistas y lo MIDE gratis:
  1 FORMA BASE      -> solo el cuerpo principal (y la segunda masa grande), con la silueta y proporciones reales
  2 PIEZAS GRANDES  -> ruedas/orugas, alas, cola, torreta, patas... UNIDAS al cuerpo (S3D.montar)
  3 DETALLES        -> escotillas, faros, rejillas, antenas... cada uno montado donde va
  4 MATERIALES      -> pintura, metal, goma, vidrio y colores, sin tocar la geometria
  5 REVISION FINAL  -> mira las 4 vistas + medidas y corrige solo defectos claros (o responde OK)
Uso (PowerShell, en esta carpeta):
    python estudio3d.py tanque                       (atajo: tanque | nave | jet | auto | helicoptero)
    python estudio3d.py "Hazme en una pagina un modelo 3D realista de una locomotora de vapor, que se pueda girar con el mouse."
    python estudio3d.py tanque --modelo-forma claude-sonnet-5-5   (modelo grande SOLO para la etapa 1; el resto con --modelo)
    python estudio3d.py tanque --hasta 2 --tope 0.05               (parar despues de la etapa 2 / tope de gasto en dolares)
Usa la clave guardada en SovNode (nunca se imprime). Todo queda en estudio3d_out/<fecha>_<nombre>/: el .html y la hoja .png de CADA etapa
y resumen.json con llamadas, tokens, costo, tiempo y la nota del benchmark por etapa.
COSTO: se calcula con la misma tabla de precios de orchestrator.py (el precio de Haiku 5.5 ahi viene de paginas de terceros: verificar)."""
import os, sys, re, json, time, base64, argparse, subprocess, urllib.request, importlib.util

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(AQUI, "src", "core"))
import project_lane as PL

_sp = importlib.util.spec_from_file_location("bench_calidad_3d", os.path.join(AQUI, "benchmarks", "bench_calidad_3d.py"))
BENCH = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(BENCH)

# USD por millon de tokens (entrada, salida): copia de orchestrator.CLOUD_PRICING_USD_PER_MTOK. Cache: escribir 1.25x, leer 0.1x.
PRECIOS = {"claude-haiku-5-5": (0.10, 0.50), "claude-sonnet-5-5": (2.0, 10.0), "claude-sonnet-5": (2.0, 10.0),
           "claude-opus-5-5": (4.0, 20.0), "claude-haiku-4-5": (1.0, 5.0), "claude-sonnet-4-6": (3.0, 15.0)}

ETAPAS = [
    ("forma", "ETAPA 1 de 5 - SOLO LA FORMA BASE. Escribe la pagina COMPLETA, pero el modelo 3D debe tener SOLO el cuerpo principal "
              "(casco, fuselaje, carroceria o torso) y, si el objeto la tiene, la segunda masa grande (torreta, cabina, cabeza). NADA de ruedas, "
              "orugas, alas, armas, antenas ni detalles: eso viene en las etapas siguientes. Pon TODO el esfuerzo en que la SILUETA de lado, desde "
              "arriba y de frente sea la del objeto real, con sus proporciones reales (usa S3D.desdeSiluetas o S3D.loft con varias secciones; "
              "para animales S3D.volumenPorPartes). Guarda cada pieza en una variable con nombre claro (cuerpo, torreta, cabina...) y deja en el "
              "codigo dos secciones vacias marcadas con los comentarios '// === PIEZAS GRANDES ===' y '// === DETALLES ===' antes de E.encuadrar."),
    ("grandes", "ETAPA 2 de 5 - PIEZAS GRANDES. Agrega en la seccion '// === PIEZAS GRANDES ===' las partes grandes que faltan para que el "
                "objeto se reconozca (segun el caso: orugas o ruedas, alas y cola, torreta y canon, rotores, patas, mastil...). Cada una UNIDA a la "
                "pieza donde nace con S3D.montar (o S3D.ala / S3D.oruga / S3D.canon), nunca con coordenadas inventadas. No cambies la forma del "
                "cuerpo salvo que las medidas o las vistas muestren que esta mal. Todavia NO pongas detalles pequenos."),
    ("detalles", "ETAPA 3 de 5 - DETALLES. Agrega en la seccion '// === DETALLES ===' entre 8 y 20 detalles que tiene el objeto real (escotillas, "
                 "faros, rejillas, antenas, manijas, escapes, remaches, ventanas...), cada uno montado sobre la pieza donde va con S3D.montar, y "
                 "S3D.carenado donde una pieza grande nace de otra para que la union no se vea clavada. No muevas las piezas grandes."),
    ("materiales", "ETAPA 4 de 5 - MATERIALES Y COLOR. Sin tocar la geometria (ni posiciones ni tamanos), dale a cada pieza su material realista "
                   "(pintura con suciedad y desgaste para la carroceria, metal para piezas mecanicas, goma oscura para ruedas u orugas, vidrio para "
                   "cristales) y una paleta coherente con el objeto real. Usa S3D.material."),
    ("revision", "ETAPA 5 de 5 - REVISION FINAL. Mira la hoja de 4 vistas y las medidas y corrige SOLO defectos claros: piezas sueltas o "
                 "flotando, algo atravesado, una proporcion claramente falsa, un lado distinto del otro. Si no hay defectos claros responde "
                 "solo la linea LISTA y luego OK."),
]
ATAJOS = dict(BENCH.PEDIDOS)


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


def costo(modelo, u):
    p = PRECIOS.get(modelo)
    if not p:
        return None
    pin, pout = p
    return (u.get("input_tokens", 0) * pin + u.get("cache_creation_input_tokens", 0) * pin * 1.25
            + u.get("cache_read_input_tokens", 0) * pin * 0.10 + u.get("output_tokens", 0) * pout) / 1e6


def llamar(key, modelo, sistema, bloques, max_tokens=12000):
    body = json.dumps({"model": modelo, "max_tokens": max_tokens,
                       "system": [{"type": "text", "text": sistema, "cache_control": {"type": "ephemeral"}}],
                       "messages": [{"role": "user", "content": bloques}]}).encode()
    req = urllib.request.Request("https://api.anthropic.com/v1/messages", data=body, headers={
        "x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        d = json.loads(r.read())
    return "".join(b.get("text", "") for b in d.get("content", [])), d.get("usage", {}), d.get("stop_reason", "")


def medir(ruta, png):
    try:
        r = subprocess.run([sys.executable, os.path.join(AQUI, "src", "core", "revisor_pagina.py"), ruta, "--segundos", "5", "--captura", png],
                           capture_output=True, text=True, timeout=120)
        lin = [l for l in r.stdout.strip().splitlines() if l.startswith("{")]
        return json.loads(lin[-1]) if lin else {"ok": None, "motivo": "el revisor no respondio"}
    except Exception as e:
        return {"ok": None, "motivo": repr(e)}


def texto_medidas(d, pedido):
    t = PL.texto_medidas(d.get("medidas"), False, pedido) + PL.texto_vistas(d.get("vistas"), False) + PL.texto_calidad(d.get("calidad"), False, pedido)
    if d.get("ok") is False and d.get("errores"):
        t += "\n\nERRORES AL EJECUTAR LA PAGINA (arreglalos primero): " + "; ".join(d["errores"][:4])
    return t


def bloque_imagen(png):
    if not png or not os.path.exists(png):
        return []
    with open(png, "rb") as fh:
        return [{"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": base64.b64encode(fh.read()).decode("ascii")}}]


def revisar(nombre, html, pedido, d):
    e, _a = PL.verificar({nombre: html}, extra_dir=None)
    e = list(e) + list(PL.revisar_3d_html(pedido, html))
    if d.get("ok") is False:
        e += ["error al EJECUTAR la pagina: %s" % x for x in (d.get("errores") or [])[:4]]
    return e


def resumen_calidad(d, pedido):
    n, desglose = BENCH.nota(d, pedido)
    c = d.get("calidad") or {}
    return {"nota": n, "desglose": desglose, "piezas": c.get("piezas"), "flotantes": c.get("flotantes"), "sueltas": c.get("sueltas"),
            "duplicados": c.get("duplicados"), "reparadas_al_cargar": c.get("reparadasAlCargar"), "unidos_al_cargar": c.get("unidosAlCargar"),
            "ok": d.get("ok"), "motivo": d.get("motivo")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pedido")
    ap.add_argument("--modelo", default=os.environ.get("SOVNODE_MODELO_ESTUDIO", "claude-haiku-5-5"))
    ap.add_argument("--modelo-forma", default="", help="modelo para la etapa 1 (forma base); por defecto el mismo de --modelo")
    ap.add_argument("--hasta", type=int, default=5)
    ap.add_argument("--tope", type=float, default=0.10, help="tope de gasto en dolares; al pasarlo se detiene")
    a = ap.parse_args()
    pedido = ATAJOS.get(a.pedido.strip().lower(), a.pedido)
    key = _clave()
    if not key:
        sys.exit("No encontre la clave de Anthropic guardada en SovNode (panel Motor). Guardala ahi, o define ANTHROPIC_API_KEY.")
    slug = a.pedido.strip().lower() if a.pedido.strip().lower() in ATAJOS else (PL._slug(PL.titulo_del_pedido(pedido) or "") or "modelo")
    carpeta = os.path.join(AQUI, "estudio3d_out", time.strftime("%Y%m%d_%H%M%S") + "_" + (slug or "modelo")[:30])
    os.makedirs(carpeta)
    sys_web = PL.SYSTEM_WEB_ES + PL.pista_3d_html(pedido, "modelo.html")
    sys_parche = PL.SYSTEM_PARCHE_ES + PL.pista_3d_html(pedido, "modelo.html", guia=False)
    registro, gasto, actual, d_prev, png_prev = [], 0.0, None, {}, None
    print("Pedido:", pedido)
    print("Carpeta:", carpeta, "\n")
    for i, (eid, instr) in enumerate(ETAPAS[:max(1, min(5, a.hasta))]):
        modelo = (a.modelo_forma or a.modelo) if i == 0 else a.modelo
        if gasto >= a.tope:
            print("TOPE de gasto alcanzado ($%.4f >= $%.2f): me detengo antes de la etapa %d." % (gasto, a.tope, i + 1)); break
        t0 = time.time(); fila = {"etapa": i + 1, "id": eid, "modelo": modelo}
        print("-> etapa %d/%d (%s) con %s ..." % (i + 1, len(ETAPAS), eid, modelo), flush=True)
        try:
            if i == 0:
                txt, u, fin = llamar(key, modelo, sys_web, [{"type": "text", "text": pedido + "\n\n" + instr}], 12000)
                _plan, arch = PL.parsear(txt)
                html = next((v for k, v in arch.items() if k.lower().endswith((".html", ".htm"))), None)
                if not html:
                    fila.update(aceptado=False, motivo="el modelo no devolvio un .html (fin: %s)" % fin)
                else:
                    actual = PL.inyectar_s3d(html); fila["aceptado"] = True
            else:
                texto = PL.prompt_edicion(pedido + "\n\n" + instr, "modelo.html", actual) + texto_medidas(d_prev, pedido)
                txt, u, fin = llamar(key, modelo, sys_parche, bloque_imagen(png_prev) + [{"type": "text", "text": texto}], 12000)
                if eid == "revision" and PL.ojos_dice_ok(txt):
                    fila.update(aceptado=True, motivo="el modelo vio el resultado bien (OK)")
                else:
                    ps = PL.parsear_parches(txt)
                    nuevo, fallos = PL.aplicar_parches(actual, ps) if ps else (actual, ["sin parches"])
                    if fallos or nuevo == actual:
                        fila.update(aceptado=False, motivo="parches no aplicables: %s" % ("; ".join(fallos)[:200] if fallos else "no cambio nada"))
                    else:
                        tmp = os.path.join(carpeta, "_prueba.html"); open(tmp, "w", encoding="utf-8").write(nuevo)
                        dn = medir(tmp, os.path.join(carpeta, "_prueba.png"))
                        ok, why = PL.aceptar_edicion("modelo.html", actual, nuevo, revisar("modelo.html", nuevo, pedido, dn))
                        fila.update(aceptado=bool(ok), motivo=("" if ok else "rechazado: " + str(why)[:200]))
                        if ok:
                            actual = nuevo
            c = costo(modelo, u); gasto += c or 0.0
            fila.update(entrada=u.get("input_tokens", 0), cache_escrito=u.get("cache_creation_input_tokens", 0), cache_leido=u.get("cache_read_input_tokens", 0),
                        salida=u.get("output_tokens", 0), costo=None if c is None else round(c, 5), fin=fin)
        except Exception as e:
            fila.update(aceptado=False, motivo="fallo la llamada: %s" % type(e).__name__)
        if actual is None:
            fila["segundos"] = round(time.time() - t0, 1); registro.append(fila)
            print("   no hay pagina con que seguir:", fila.get("motivo")); break
        ruta = os.path.join(carpeta, "etapa%d_%s.html" % (i + 1, eid)); png = ruta.replace(".html", ".png")
        open(ruta, "w", encoding="utf-8").write(actual)
        d_prev = medir(ruta, png); png_prev = png if os.path.exists(png) else None
        fila["calidad"] = resumen_calidad(d_prev, pedido); fila["segundos"] = round(time.time() - t0, 1)
        registro.append(fila)
        cq = fila["calidad"]
        print("   %s | nota %s | piezas %s, flotantes %s, sueltas %s, duplicados %s | %s tokens salida | $%s | %ss%s" % (
            "aceptada" if fila.get("aceptado") else "NO aplicada", "?" if cq["nota"] is None else cq["nota"], cq["piezas"], cq["flotantes"],
            cq["sueltas"], cq["duplicados"], fila.get("salida", "?"), "?" if fila.get("costo") is None else "%.4f" % fila["costo"], fila["segundos"],
            "" if fila.get("aceptado") else " (" + str(fila.get("motivo", ""))[:120] + ")"), flush=True)
    if actual:
        open(os.path.join(carpeta, "final.html"), "w", encoding="utf-8").write(actual)
    json.dump({"pedido": pedido, "modelo": a.modelo, "modelo_forma": a.modelo_forma or a.modelo, "gasto_usd": round(gasto, 5), "etapas": registro},
              open(os.path.join(carpeta, "resumen.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("\nGASTO TOTAL: $%.4f (%d llamadas) | precio de Haiku 5.5 tomado de terceros: verificar en tu consola" % (gasto, len(registro)))
    print("Abre final.html y compara las hojas etapaN_*.png en:", carpeta)


if __name__ == "__main__":
    main()
