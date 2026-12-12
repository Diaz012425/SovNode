"""
sesion_eventos.py - Avisos de lo que pasa en la sesion para el panel "Progreso" (2-dic-2026).

Cualquier parte de SovNode llama avisar("archivo", ruta=..., accion="escrito"|"editado") o avisar("busqueda", consulta=...).
La ventana se suscribe con escuchar(fn). Nunca lanza: si no hay nadie escuchando o un oyente falla, no pasa nada.
"""
_oyentes = []


def escuchar(fn) -> None:
    if callable(fn) and fn not in _oyentes:
        _oyentes.append(fn)


def dejar(fn) -> None:
    try:
        _oyentes.remove(fn)
    except ValueError:
        pass


def avisar(tipo: str, **datos) -> None:
    for fn in list(_oyentes):
        try:
            fn(tipo, datos)
        except Exception:
            pass
