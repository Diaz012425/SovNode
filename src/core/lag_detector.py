# -*- coding: utf-8 -*-
"""lag_detector.py -- Detector de "lagazos" de la interfaz (3-dic-2026). ENCENDIDO por defecto (3-dic, pedido de Stephen); apagar: SOVNODE_LAG=0.
Un temporizador en el hilo de la interfaz (Qt) late cada 40 ms. Un hilo vigilante revisa que el latido siga llegando; si pasan mas de
UMBRAL_MS sin latido, la interfaz esta TRABADA: el vigilante captura la pila del hilo principal (que codigo la esta bloqueando) y la guarda
en logs/lag.txt. Asi se sabe QUE linea causa cada tirón, en vez de adivinar. No cambia nada del comportamiento; si falla, no hace nada."""
import os, sys, time, threading, traceback

UMBRAL_MS = int(os.environ.get("SOVNODE_LAG_MS", "120") or 120)


def instalar(app, carpeta_logs: str) -> None:
    try:
        if os.environ.get("SOVNODE_LAG", "1").strip() == "0":
            return
        from PyQt6.QtCore import QTimer
        os.makedirs(carpeta_logs, exist_ok=True)
        ruta = os.path.join(carpeta_logs, "lag.txt")
        try:   # que el registro no crezca sin limite: si pasa de 2 MB se empieza de nuevo (queda el anterior como lag.old.txt)
            if os.path.isfile(ruta) and os.path.getsize(ruta) > 2_000_000:
                os.replace(ruta, os.path.join(carpeta_logs, "lag.old.txt"))
        except Exception:
            pass
        estado = {"ultimo": time.monotonic(), "visto": False, "pila": None, "n": 0}
        principal = threading.main_thread().ident

        def latido():
            ahora = time.monotonic()
            gap = (ahora - estado["ultimo"]) * 1000.0
            if gap > UMBRAL_MS + 40 and estado["pila"] is not None:
                estado["n"] += 1
                with open(ruta, "a", encoding="utf-8") as fh:
                    fh.write("\n=== TIRON #%d: interfaz trabada ~%d ms (%s) ===\n" % (estado["n"], gap, time.strftime("%H:%M:%S")))
                    fh.write(estado["pila"])
            estado["ultimo"] = ahora
            estado["pila"] = None

        def vigilante():
            while True:
                time.sleep(0.03)
                try:
                    if (time.monotonic() - estado["ultimo"]) * 1000.0 > UMBRAL_MS and estado["pila"] is None:
                        fr = sys._current_frames().get(principal)
                        if fr is not None:
                            # las 14 llamadas mas recientes, de la mas profunda hacia arriba
                            estado["pila"] = "".join(traceback.format_stack(fr)[-14:])
                except Exception:
                    pass

        t = QTimer(app)
        t.setInterval(40)
        t.timeout.connect(latido)
        t.start()
        app._sn_lag_timer = t
        threading.Thread(target=vigilante, daemon=True, name="sn-lag").start()
        with open(ruta, "a", encoding="utf-8") as fh:
            fh.write("--- detector de tirones activo (umbral %d ms) %s ---\n" % (UMBRAL_MS, time.strftime("%Y-%m-%d %H:%M:%S")))
    except Exception:
        pass
