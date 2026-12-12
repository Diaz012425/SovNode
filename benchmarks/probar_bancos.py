import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ)  # vive en benchmarks/ pero corre desde la raiz del proyecto
"""Prueba si tu red llega a los bancos de fotos. No descarga fotos y no necesita claves.
Un codigo 401/403/400 es BUENA senal: el servidor respondio (solo falta la clave)."""
import urllib.request, urllib.error, time
SITIOS = [
    ("Pexels API",       "https://api.pexels.com/v1/search?query=barbershop&per_page=1"),
    ("Pexels imagenes",  "https://images.pexels.com/"),
    ("Pixabay API",      "https://pixabay.com/api/?q=barbershop"),
    ("Pixabay imagenes", "https://cdn.pixabay.com/"),
    ("Unsplash API",     "https://api.unsplash.com/search/photos?query=barbershop"),
    ("Unsplash imagenes","https://images.unsplash.com/"),
]
for nombre, url in SITIOS:
    t = time.time()
    try:
        r = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "SovNode-prueba"}), timeout=10)
        est = "responde %s" % r.status
    except urllib.error.HTTPError as e:
        est = "responde %s (el servidor SI contesta)" % e.code
    except Exception as e:
        est = "NO llega: %s" % str(e)[:70]
    print("%-18s %-45s %.1fs" % (nombre, est, time.time() - t))
