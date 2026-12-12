# -*- coding: utf-8 -*-
"""pensamientos_humanos.py -- Pasos del panel "Trabajo" en lenguaje humano (3-dic-2026).
Convierte "Leyó main.py", "Lista de calidad: ...", "Llamada a claude-haiku-5-5 · $0.0043" en frases como "Echándole un ojo a main.py",
"Rumiando cómo armar esto…". Solo cambia lo que se MUESTRA; el texto tecnico original queda en el tooltip (pasar el mouse) y en la Terminal.
Lo que no se reconoce (avisos, errores, datos nuevos) se deja igual: nunca se oculta informacion importante. El costo se sigue mostrando.
Elige la variante con un hash del texto: el mismo paso siempre dice lo mismo, pero distintos pasos varian. Nunca lanza."""
import re, zlib


def _pick(opciones, clave: str) -> str:
    return opciones[zlib.crc32(clave.encode("utf-8", "ignore")) % len(opciones)]


_MODELO_EN = ["Figuring out how to build this…", "Turning the idea over…", "Thinking about the best way to solve it…", "Sorting out the ideas…", "Picturing how it should look…"]
_CALIDAD_EN = ["Working out what it needs to get right", "Going over what the result should have", "Setting the bar for a good result"]

_MODELO = ["Rumiando cómo armar esto…", "Dándole vueltas a la idea…", "Pensando cómo resolverlo mejor…", "Ordenando las ideas…", "Imaginando cómo debería quedar…"]
_CALIDAD = ["Pensando qué tiene que cumplir para quedar bien", "Repasando qué debería tener el resultado", "Fijando la vara de lo que sería un buen resultado"]


def _en() -> bool:
    try:
        import langfix
        return langfix.ingles()
    except Exception:
        return False


def humanizar_paso(kind: str, text: str) -> str:
    """Frase humana para un paso; en ingles si la interfaz esta en ingles (4-dic, langfix)."""
    if _en():
        return _humanizar_en(kind, text)
    try:
        t = (text or "").strip()
        if not t or kind == "warn":
            return t
        m = re.match(r"^Leyó (.+)$", t)
        if m:
            return _pick(["Echándole un ojo a %s", "Leyendo %s con calma", "Repasando %s"], t) % m.group(1)
        if t == "Leyó un archivo":
            return "Leyendo un archivo con calma"
        if t == "Listó la carpeta":
            return _pick(["Dando una vuelta por la carpeta", "Viendo qué hay en la carpeta"], t)
        if t == "Ejecutó un comando":
            return _pick(["Probando algo en la terminal", "Haciendo una prueba rápida"], t)
        m = re.match(r"^Creó (.+)$", t)
        if m:
            return _pick(["Listo, armé %s", "Terminé de darle forma a %s"], t) % m.group(1)
        m = re.match(r"^Editó (?!con )(.+)$", t)
        if m:
            return _pick(["Listo, ajusté %s", "Dejé %s como pediste"], t) % m.group(1)
        if t.startswith("Editó con") and "copia de seguridad" in t:
            return "Hice los ajustes y guardé una copia por si acaso"
        if t.startswith("Reescribió el archivo"):
            return "Rehice el archivo y guardé una copia por si acaso"
        if t.startswith("Llamada a "):
            costo = re.findall(r"\$\d+(?:\.\d+)?", t)
            return "Consulté al modelo" + (" · " + costo[0] if costo else "")
        if t.startswith("Lista de calidad"):
            return _pick(_CALIDAD, t)
        if t.startswith("Revisión automática"):
            return "Revisé el resultado: todo en orden" if "sin problemas" in t else "Revisé el resultado y hay algo que pulir"
        if t.startswith("Miró la captura"):
            return "Lo miré en pantalla: se ve bien" if "sin defectos" in t else "Mirando cómo se ve en pantalla"
        if t.startswith("Corrigió tras mirar"):
            return "Pulí un detalle visual tras mirarlo"
        if t.startswith("Una sola llamada al modelo"):
            return "Lo escribí de una sola vez y lo revisé"
        if t.startswith("Pidiendo una corrección"):
            return "Algo no cuadró; lo estoy corrigiendo"
        if t.startswith("Escribiendo") and "llamada" in t:
            return "Escribiendo todo de una vez… puede tardar un ratito"
        if kind == "model":   # el plan/texto libre del modelo: se muestra como pensamiento abstracto (el original queda en el tooltip)
            return _pick(_MODELO, t)
        return t
    except Exception:
        return text or ""


def _humanizar_en(kind: str, text: str) -> str:
    try:
        t = (text or "").strip()
        if not t:
            return t
        if kind == "warn":
            try:
                import langfix
                return langfix.traducir(t)
            except Exception:
                return t
        m = re.match(r"^Leyó (.+)$", t)
        if m:
            return _pick(["Taking a look at %s", "Reading %s carefully", "Going over %s"], t) % m.group(1)
        if t == "Leyó un archivo":
            return "Reading a file carefully"
        if t == "Listó la carpeta":
            return _pick(["Looking around the folder", "Seeing what's in the folder"], t)
        if t == "Ejecutó un comando":
            return _pick(["Trying something in the terminal", "Running a quick test"], t)
        m = re.match(r"^Creó (.+)$", t)
        if m:
            return _pick(["Done, I built %s", "Finished shaping %s"], t) % m.group(1)
        m = re.match(r"^Editó (?!con )(.+)$", t)
        if m:
            return _pick(["Done, I adjusted %s", "Left %s the way you asked"], t) % m.group(1)
        if t.startswith("Editó con") and "copia de seguridad" in t:
            return "Made the changes and saved a backup just in case"
        if t.startswith("Reescribió el archivo"):
            return "Redid the file and saved a backup just in case"
        if t.startswith("Llamada a "):
            costo = re.findall(r"\$\d+(?:\.\d+)?", t)
            return "Asked the model" + (" · " + costo[0] if costo else "")
        if t.startswith("Lista de calidad"):
            return _pick(_CALIDAD_EN, t)
        if t.startswith("Revisión automática"):
            return "Checked the result: all good" if "sin problemas" in t else "Checked the result and something needs polish"
        if t.startswith("Miró la captura"):
            return "Looked at it on screen: it looks right" if "sin defectos" in t else "Checking how it looks on screen"
        if t.startswith("Corrigió tras mirar"):
            return "Polished a visual detail after looking at it"
        if t.startswith("Una sola llamada al modelo"):
            return "Wrote it in one go and checked it"
        if t.startswith("Pidiendo una corrección"):
            return "Something didn't add up; fixing it"
        if t.startswith("Escribiendo") and "llamada" in t:
            return "Writing it all in one go… this can take a moment"
        if kind == "model":
            return _pick(_MODELO_EN, t)
        try:
            import langfix
            return langfix.traducir(t)
        except Exception:
            return t
    except Exception:
        return text or ""
