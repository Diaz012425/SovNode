"""Corre un juego pygame SIN ventana con teclas simuladas y devuelve una 'firma' de lo que se dibujo (JSON en la ultima linea).
Sirve para saber si el juego RESPONDE a las teclas: se compara la firma sin teclas contra la firma con teclas.
Uso: python runtime_teclas.py archivo.py cuadros [teclas]   (teclas separadas por coma: right,space,left,up,down,a,d,w,s,return)"""
import os, sys, json, random, types, runpy, hashlib

DEFECTO = "up,left,down,right,space,w,a,s,d,return"


def _harness(path, frames, keys):
    os.environ["SDL_VIDEODRIVER"] = "dummy"
    os.environ["SDL_AUDIODRIVER"] = "dummy"
    import pygame
    random.seed(1234)
    try:
        import numpy
        numpy.random.seed(1234)
    except Exception:
        pass
    nombres = {"left": pygame.K_LEFT, "right": pygame.K_RIGHT, "up": pygame.K_UP, "down": pygame.K_DOWN,
               "space": pygame.K_SPACE, "a": pygame.K_a, "d": pygame.K_d, "w": pygame.K_w, "s": pygame.K_s,
               "return": pygame.K_RETURN}
    seq = [nombres[k] for k in keys if k in nombres]
    BLOQUE = 5   # bloques cortos: un personaje que muere rapido (serpiente) igual recibe varias teclas a tiempo
    st = {"n": 0, "held": None, "hashes": []}

    class Pressed:
        # copia del estado en el momento de llamar (como pygame real): una lectura vieja no se actualiza sola
        def __init__(self, held):
            self.held = held

        def __getitem__(self, k):
            return bool(self.held is not None and k == self.held)

    pygame.key.get_pressed = lambda: Pressed(st["held"])
    pygame.time.get_ticks = lambda: st["n"] * 16
    pygame.time.Clock = lambda: types.SimpleNamespace(tick=lambda *a: 16, get_fps=lambda: 60.0)

    class Stop(Exception):
        pass

    def paso():
        n = st["n"]
        nueva = seq[(n // BLOQUE) % len(seq)] if seq else None
        if nueva != st["held"]:
            if st["held"] is not None:
                pygame.event.post(pygame.event.Event(pygame.KEYUP, key=st["held"], mod=0))
            if nueva is not None:
                pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=nueva, mod=0, unicode=""))
            st["held"] = nueva
        surf = pygame.display.get_surface()
        if surf is not None:
            st["hashes"].append(hashlib.md5(pygame.image.tostring(surf, "RGB")).hexdigest())
        st["n"] += 1
        if st["n"] >= frames:
            raise Stop()

    real_flip, real_update = pygame.display.flip, pygame.display.update

    def flip():
        real_flip()
        paso()

    def update(*a, **k):
        real_update(*a, **k)
        paso()

    pygame.display.flip = flip
    pygame.display.update = update
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(path)))   # como `python juego.py`: que se pueda importar juego_ayudas.py
        runpy.run_path(path, run_name="__main__")
    except Stop:
        pass
    return st["hashes"]


if __name__ == "__main__":
    path = sys.argv[1]
    frames = int(sys.argv[2]) if len(sys.argv) > 2 else 300
    keys = [k for k in (sys.argv[3].split(",") if len(sys.argv) > 3 else []) if k]
    try:
        h = _harness(path, frames, keys)
        print(json.dumps({"ok": True, "frames": len(h), "firma": hashlib.md5("".join(h).encode()).hexdigest(),
                          "cuadros_distintos": len(set(h))}))
    except BaseException as e:
        print(json.dumps({"ok": False, "error": "%s: %s" % (type(e).__name__, e)}))
