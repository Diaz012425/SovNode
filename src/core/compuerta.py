# -*- coding: utf-8 -*-
"""compuerta (nivel 1): decide si un paso OPCIONAL (p. ej. la llamada extra de correccion) vale la pena. Reglas fijas en Python, $0.

SOVNODE_COMPUERTA:
  "0"                  apagada: no hace nada y no escribe registro.
  "" / "observar"      (POR DEFECTO) solo REGISTRA lo que habria decidido; el paso se ejecuta como siempre.
  "1"                  activa: si la regla dice "saltar" un paso con problemas solo blandos, no se hace la llamada.

Reglas (los numeros iniciales son SUPOSICIONES, no medidas: se calibran con el registro):
  1. Con algun problema GRAVE el paso siempre se ejecuta (una pagina rota no se deja).
  2. Con solo problemas blandos: se salta si el costo estimado pasa del umbral (SOVNODE_COMPUERTA_UMBRAL, USD) o si el gasto del turno
     mas el costo estimado pasa del tope (SOVNODE_COMPUERTA_TOPE, USD; sin tope por defecto).
  3. Sin problemas no hay nada que decidir.
Registro: registros/compuerta.jsonl (una linea por decision y una por resultado). Nunca lanza errores."""
import json, os, time

_P_IN, _P_OUT = 0.10 / 1e6, 0.50 / 1e6   # Haiku 5.5 por token; otros modelos: pasar precios a estimar_costo
UMBRAL_DEFECTO = 0.005                   # suposicion inicial, USD por llamada extra
_RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def modo() -> str:
    v = str(os.environ.get("SOVNODE_COMPUERTA", "observar")).strip().lower()
    if v in ("0", "off", "no"):
        return "apagada"
    if v in ("1", "on", "activa", "si"):
        return "activa"
    return "observar"


def _num(nombre, defecto):
    try:
        v = os.environ.get(nombre)
        return float(v) if v not in (None, "") else defecto
    except Exception:
        return defecto


def estimar_costo(chars_entrada: int, chars_salida: int, precio_in: float = _P_IN, precio_out: float = _P_OUT) -> float:
    """Costo aproximado en USD (3.5 caracteres por token; es una estimacion, no la factura)."""
    return round(max(0, chars_entrada) / 3.5 * precio_in + max(0, chars_salida) / 3.5 * precio_out, 6)


def regla(graves: int, blandos: int, costo_est: float, gastado: float = 0.0, tope=None, umbral=None):
    """(accion, motivo) con accion en 'ejecutar' | 'saltar'. Funcion pura, sin efectos."""
    umbral = UMBRAL_DEFECTO if umbral is None else umbral
    if graves > 0:
        return "ejecutar", "hay %d problema(s) grave(s)" % graves
    if blandos <= 0:
        return "saltar", "no hay nada que corregir"
    if tope is not None and gastado + costo_est > tope:
        return "saltar", "el gasto del turno (%.4f) mas esta llamada (%.4f) pasa el tope (%.4f)" % (gastado, costo_est, tope)
    if costo_est > umbral:
        return "saltar", "solo problemas blandos y la llamada cuesta %.4f (> umbral %.4f)" % (costo_est, umbral)
    return "ejecutar", "solo problemas blandos pero es barata (%.4f <= %.4f)" % (costo_est, umbral)


def _ruta():
    return os.environ.get("SOVNODE_COMPUERTA_LOG") or os.path.join(_RAIZ, "registros", "compuerta.jsonl")


def registrar(evento: dict) -> None:
    try:
        if modo() == "apagada":
            return
        r = _ruta()
        os.makedirs(os.path.dirname(r), exist_ok=True)
        with open(r, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(dict(evento, t=round(time.time(), 1)), ensure_ascii=False) + "\n")
    except Exception:
        pass


def consultar(paso: str, errores, graves: int, chars_entrada: int, chars_salida: int, gastado: float = 0.0, precios=None) -> dict:
    """Llamar ANTES del paso opcional. Devuelve {'ejecutar': bool, 'teorica': ..., 'motivo': ..., 'costo_est': ..., 'n_antes': ...}.
    En modo observar 'ejecutar' es siempre True; 'teorica' dice que se habria hecho."""
    dec = {"ejecutar": True, "teorica": "ejecutar", "motivo": "", "costo_est": 0.0, "n_antes": 0, "paso": paso, "modo": "apagada"}
    try:
        dec["modo"] = modo()
        if dec["modo"] == "apagada":
            return dec
        n = len(errores or [])
        pi, po = precios if precios else (_P_IN, _P_OUT)
        c = estimar_costo(chars_entrada, chars_salida, pi, po)
        acc, why = regla(int(graves), n - int(graves), c, gastado, _num("SOVNODE_COMPUERTA_TOPE", None), _num("SOVNODE_COMPUERTA_UMBRAL", None))
        dec.update(teorica=acc, motivo=why, costo_est=c, n_antes=n, ejecutar=(acc == "ejecutar" or dec["modo"] != "activa"))
        registrar({"ev": "decision", "paso": paso, "modo": dec["modo"], "teorica": acc, "se_ejecuta": dec["ejecutar"],
                   "motivo": why, "costo_est": c, "problemas": n, "graves": int(graves)})
    except Exception:
        dec["ejecutar"] = True
    return dec


def cerrar(dec: dict, errores_despues, llamadas_extra: int = 0) -> None:
    """Llamar DESPUES del paso con la lista final de problemas: deja el resultado en el registro (sirve para el nivel 2)."""
    try:
        if not dec or dec.get("modo") == "apagada":
            return
        registrar({"ev": "resultado", "paso": dec.get("paso"), "se_ejecuto": bool(dec.get("ejecutar")) and llamadas_extra > 0,
                   "problemas_antes": dec.get("n_antes", 0), "problemas_despues": len(errores_despues or []), "llamadas_extra": llamadas_extra})
    except Exception:
        pass


def resumen(ruta: str = None) -> dict:
    """Agrega el registro por paso: veces, cuantas se ejecutaron, cuantas habria saltado, y problemas quitados en promedio al ejecutar."""
    out = {}
    try:
        with open(ruta or _ruta(), encoding="utf-8") as fh:
            for lin in fh:
                try:
                    e = json.loads(lin)
                except Exception:
                    continue
                s = out.setdefault(e.get("paso", "?"), {"decisiones": 0, "habria_saltado": 0, "ejecutados": 0, "quitados": 0})
                if e.get("ev") == "decision":
                    s["decisiones"] += 1
                    s["habria_saltado"] += 1 if e.get("teorica") == "saltar" else 0
                elif e.get("ev") == "resultado" and e.get("se_ejecuto"):
                    s["ejecutados"] += 1
                    s["quitados"] += e.get("problemas_antes", 0) - e.get("problemas_despues", 0)
        for s in out.values():
            s["quitados_prom"] = round(s["quitados"] / s["ejecutados"], 2) if s["ejecutados"] else None
    except Exception:
        pass
    return out
