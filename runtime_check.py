"""Corre un juego pygame SIN ventana N cuadros y devuelve metricas de comportamiento (JSON en la ultima linea).
Generico: observa los objetos `player` y `bots` del modulo en cada pygame.display.flip().
Uso: python runtime_check.py archivo.py [cuadros]"""
import os, sys, json, math, runpy, types


def _harness(path, frames):
    os.environ["SDL_VIDEODRIVER"] = "dummy"
    os.environ["SDL_AUDIODRIVER"] = "dummy"
    import pygame
    snaps = []
    real_flip = pygame.display.flip
    real_update = pygame.display.update

    class Stop(Exception):
        pass

    def _snap(g):
        p = g.get("player")
        snap = {}
        if p is not None and hasattr(p, "body") and p.body:
            snap["pid"] = id(p)
            snap["head"] = list(p.body[0][:2])
        ball = g.get("ball")
        if ball is not None:
            _gv = (lambda k: ball.get(k)) if isinstance(ball, dict) else (lambda k: getattr(ball, k, None))
            if _gv("x") is not None and _gv("y") is not None:
                snap["ball"] = [float(_gv("x")), float(_gv("y")), float(_gv("vx") or 0), float(_gv("vy") or 0)]
        bots = g.get("bots")
        if isinstance(bots, list) and bots and getattr(bots[0], "body", None):
            snap["bot0"] = list(bots[0].body[0][:2])
        if isinstance(bots, list):
            snap["bots_alive"] = sum(1 for b in bots if getattr(b, "alive", True))
            snap["bots"] = len(bots)
        snaps.append(snap)
        if len(snaps) >= frames:
            raise Stop()

    def flip():
        real_flip()
        _snap(sys._getframe(1).f_globals)

    def update(*a, **k):
        real_update(*a, **k)
        _snap(sys._getframe(1).f_globals)

    pygame.display.flip = flip
    pygame.display.update = update
    pygame.mouse.get_pos = lambda: (600, 300)  # mouse fijo a la derecha del centro
    pygame.time.Clock = lambda: types.SimpleNamespace(tick=lambda *a: 0)
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(path)))   # como `python juego.py`: que se pueda importar juego_ayudas.py
        runpy.run_path(path, run_name="__main__")
    except Stop:
        pass
    return snaps


def analizar(snaps):
    r = {"frames": len(snaps)}
    pids = [s.get("pid") for s in snaps if "pid" in s]
    r["reapariciones_jugador"] = sum(1 for a, b in zip(pids, pids[1:]) if a != b)
    heads = [s["head"] for s in snaps if "head" in s]
    saltos = [math.dist(a, b) for a, b in zip(heads, heads[1:])]
    r["salto_max_px"] = round(max(saltos), 1) if saltos else 0
    balls = [s["ball"] for s in snaps if "ball" in s]
    if balls:
        r["reinicios_pelota"] = sum(1 for a, b in zip(balls, balls[1:]) if abs(b[0] - a[0]) > 200)
        r["rebotes_pelota"] = sum(1 for a, b in zip(balls, balls[1:]) if a[2] * b[2] < 0)
    b0 = [s["bot0"] for s in snaps if "bot0" in s]
    pasos = sorted(math.dist(a, b) for a, b in zip(b0, b0[1:]) if math.dist(a, b) < 50)
    if pasos:
        r["bot_paso_mediano_px"] = round(pasos[len(pasos) // 2], 2)
    ba = [s["bots_alive"] for s in snaps if "bots_alive" in s]
    if ba:
        r["bots_vivos_al_final"] = ba[-1]
        r["bots_total"] = snaps[-1]["bots"]
    return r


if __name__ == "__main__":
    path = sys.argv[1]
    frames = int(sys.argv[2]) if len(sys.argv) > 2 else 300
    try:
        print(json.dumps({"ok": True, **analizar(_harness(path, frames))}))
    except BaseException as e:
        print(json.dumps({"ok": False, "error": "%s: %s" % (type(e).__name__, e)}))
