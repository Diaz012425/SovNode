import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ)  # vive en benchmarks/ pero corre desde la raiz del proyecto
"""Mide gratis (sin API) lo automatico de RUBRICA.md para un juego pygame. Uso: python calidad_auto.py juego.py carpeta_salida
Corre el juego SIN ventana, guarda capturas (cuadro 60 y 240) y escribe metricas.json. Todo lo marcado 'heuristica' es una pista, NO una medicion exacta."""
import os, sys, re, json, random, runpy, types

def medir(path, out):
    os.makedirs(out, exist_ok=True)
    src = open(path, encoding="utf-8", errors="replace").read()
    os.environ["SDL_VIDEODRIVER"] = "dummy"; os.environ["SDL_AUDIODRIVER"] = "dummy"
    import pygame
    random.seed(7)
    st = {"n": 0, "colores": {}, "hashes": set(), "error": None}
    orig_flip, orig_update = pygame.display.flip, pygame.display.update
    class Stop(Exception): pass
    def tick():
        st["n"] += 1
        s = pygame.display.get_surface()
        if s is None: return
        if st["n"] in (60, 240):
            pygame.image.save(s, os.path.join(out, "captura_%d.png" % st["n"]))
        if st["n"] % 10 == 0:
            w, h = s.get_size()
            for x in range(0, w, max(1, w // 40)):
                for y in range(0, h, max(1, h // 30)):
                    c = tuple(v // 16 * 16 for v in s.get_at((x, y))[:3])   # agrupa colores casi iguales
                    st["colores"][c] = st["colores"].get(c, 0) + 1
            st["hashes"].add(hash(pygame.image.tostring(s, "RGB")[::97]))
        if st["n"] >= 240: raise Stop()
    pygame.display.flip = lambda: (orig_flip(), tick())[1]
    pygame.display.update = lambda *a: (orig_update(*a), tick())[1]
    pygame.time.Clock = lambda: types.SimpleNamespace(tick=lambda *a: 16, get_fps=lambda: 60.0)
    pygame.time.delay = lambda *a: None; pygame.time.wait = lambda *a: None
    sys.path.insert(0, os.path.dirname(os.path.abspath(path)))
    try:
        runpy.run_path(path, run_name="__main__")
    except Stop: pass
    except SystemExit: pass
    except BaseException as e: st["error"] = "%s: %s" % (type(e).__name__, str(e)[:150])
    total = sum(st["colores"].values()) or 1
    # colores "principales": los que ocupan >=3% de lo muestreado
    principales = [c for c, n in st["colores"].items() if n / total >= 0.03]
    m = {
        "corre_240_cuadros": st["error"] is None and st["n"] >= 240,
        "cuadros_vistos": st["n"], "error": st["error"],
        "colores_principales": len(principales),
        "colores_6_o_menos": len(principales) <= 6,
        "cuadros_distintos_de_24": len(st["hashes"]),
        "heuristica_contornos": bool(re.search(r"draw\.(rect|circle|ellipse|polygon)\([^)\n]*,\s*[1-9]\d*\s*\)|rect_contorno|circulo_contorno|OUTLINE|outline|contorno|borde", src, re.I)),
        "heuristica_formas_redondeadas": bool(re.search(r"border_radius|draw\.(circle|ellipse)", src)),
        "heuristica_jugo_temblor_o_particulas": bool(re.search(r"shake|temblor|particle|particula|sparks?|explos", src, re.I)),
        "heuristica_sonido": bool(re.search(r"mixer|\.play\(", src)),
        "heuristica_texto_en_pantalla": bool(re.search(r"font\.|\.render\(|\btexto\(", src)),
        "heuristica_reiniciar": bool(re.search(r"game_over|gameover|restart|reiniciar|K_r\b", src, re.I)),
        "lineas_codigo": len(src.splitlines()),
    }
    json.dump(m, open(os.path.join(out, "metricas.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return m

if __name__ == "__main__":
    print(json.dumps(medir(sys.argv[1], sys.argv[2]), ensure_ascii=False))
