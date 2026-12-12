import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ)  # vive en benchmarks/ pero corre desde la raiz del proyecto
"""
bench_chunks.py - Banco GRATIS (sin API) para medir si Python elige el trozo correcto del archivo a partir del pedido.

Metodos:
  palabras    = rank_chunks de local_edit.py (palabras + diccionario es->en + categorias + pesos por rareza)
  embeddings  = significado (el mismo modelo multilingue del RAG de SovNode), similitud coseno pedido vs trozo
  combinado   = lo que usa SovNode: palabras + embeddings mezclados (rank_chunks_hybrid)

Dos grupos de casos:
  DESARROLLO  (mario.py, agar_io.py): ya los vi mientras mejoraba el metodo, asi que su puntaje esta algo inflado.
  RESERVADO   (juego_calculadora.py): sus pedidos y respuestas correctas se escribieron ANTES de correr nada sobre ese
              archivo. Este es el numero honesto.
Los trozos aceptables se dan como rangos de lineas; un trozo cuenta si se solapa con alguno de esos rangos.

Acierto@1 = el mejor trozo es aceptable. Acierto@2 = alguno de los 2 mejores lo es (lo que se le manda al modelo).

Uso:  python bench_chunks.py [--detalle]
Los embeddings necesitan el modelo local de fastembed (el que ya usa SovNode); si no esta disponible se avisa y solo se mide
'palabras'. No cuesta nada y no llama a ningun modelo de chat.
"""
import os
import sys
import warnings

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src", "core"))
warnings.filterwarnings("ignore")
import local_edit as LE  # noqa: E402

M, A, C = "mario.py", "agar_io.py", "juego_calculadora.py"
# (archivo, pedido, [rangos de lineas aceptables], tipo)
DESARROLLO = [
    (M, "cambia el color del cielo", [(47, 86), (478, 528)], "concreto"),
    (M, "haz que mario salte mas alto", [(298, 332)], "concreto"),
    (M, "haz que mario corra mas rapido", [(298, 332)], "concreto"),
    # corregido tras ver los resultados: el dibujo del Goomba (comentario "Detailed animated Goombas") empieza en 572-603 y
    # SIGUE en 604-643 (pies, cuerpo y cabeza); el corte de trozos lo parte en dos. Ambos son correctos.
    (M, "cambia como se ven los enemigos", [(572, 643)], "concreto"),
    (M, "agrega mas monedas al nivel", [(97, 161), (165, 193), (204, 243)], "concreto"),
    (M, "cambia como se dibuja mario", [(645, 680)], "concreto"),
    (M, "mejora las tuberias", [(531, 569)], "concreto"),
    (M, "haz que el hongo se vea mejor", [(160, 163), (604, 643)], "concreto"),
    (M, "cuando mario muera que reinicie el nivel", [(165, 201)], "concreto"),
    (M, "cambia el mensaje de game over", [(682, 690)], "concreto"),
    (A, "haz que los bots sean mas rapidos", [(122, 128)], "concreto"),
    (A, "cambia el color de la comida", [(21, 22), (171, 210)], "concreto"),
    (A, "haz que el jugador se mueva mas rapido", [(50, 71)], "concreto"),
    (A, "cambia como se ven los bots", [(31, 37), (171, 210)], "concreto"),
    (A, "agrega un ranking de jugadores", [(211, 216)], "concreto"),
    (A, "haz que los bots huyan mejor", [(75, 121)], "concreto"),
    (A, "cuando me coma un bot que crezca mas", [(131, 168)], "concreto"),
    (A, "cambia el tamano inicial del jugador", [(7, 19)], "concreto"),
    (A, "agrega una cuadricula al fondo", [(171, 210)], "concreto"),
    (M, "mejora los graficos", [(478, 690), (12, 23)], "vago"),
    (A, "mejora los graficos", [(171, 216), (21, 37), (7, 19)], "vago"),
    (M, "hazlo mas dificil", [(97, 161), (204, 243), (298, 332), (375, 414), (165, 201)], "vago"),
    (A, "hazlo mas dificil", [(122, 128), (82, 121), (50, 71)], "vago"),
    (M, "hazlo mas bonito", [(478, 690), (12, 23), (47, 86)], "vago"),
    (A, "hazlo mas bonito", [(171, 216), (21, 37), (7, 19)], "vago"),
    (M, "hazlo mas divertido", [(97, 161), (157, 163), (204, 243), (298, 332), (459, 475)], "vago"),
    (A, "hazlo mas divertido", [(82, 121), (131, 168), (50, 71), (211, 216)], "vago"),
]
# Escritos ANTES de ver como responde el metodo sobre juego_calculadora.py (solo lei el archivo).
RESERVADO = [
    (C, "cambia el color de los botones", [(5, 26), (228, 241)], "concreto"),
    (C, "dame mas tiempo para contestar", [(93, 94), (111, 111), (221, 226)], "concreto"),
    (C, "agrega mas vidas", [(86, 86), (132, 132)], "concreto"),
    (C, "cambia el mensaje cuando pierdes", [(250, 255)], "concreto"),
    (C, "haz las preguntas mas dificiles", [(29, 49)], "concreto"),
    (C, "cambia como se ve la barra de tiempo", [(221, 226)], "concreto"),
    (C, "cambia el tipo de letra", [(77, 79)], "concreto"),
    (C, "que el puntaje suba mas rapido", [(103, 106)], "concreto"),
    (C, "cuando acierto que me de mas bonus", [(98, 125)], "concreto"),
    (C, "mejora los graficos", [(203, 258)], "vago"),
    (C, "hazlo mas dificil", [(29, 49), (93, 94), (111, 111), (86, 86)], "vago"),
    (C, "hazlo mas divertido", [(98, 125), (29, 49), (103, 106)], "vago"),
    (C, "hazlo mas bonito", [(203, 258), (5, 26)], "vago"),
]


def aceptable(it, rangos):
    return any(it["start"] <= b and it["end"] >= a for a, b in rangos)


def evaluar(casos, titulo, detalle, emb):
    E, emb_ok = emb
    res = {m: {"concreto": [0, 0, 0, 0], "vago": [0, 0, 0, 0]} for m in ("palabras", "embeddings", "combinado")}
    cache = {}
    for archivo, pedido, rangos, tipo in casos:
        if archivo not in cache:
            src = open(os.path.join(ROOT, "workspace", archivo), encoding="utf-8").read()
            items = LE.outline_python(src) + LE.loop_chunks(src)
            cands = [i for i in items if i["kind"] in ("def", "loop") and not LE._is_big_parent(i, items)]
            cache[archivo] = (src, items, cands, {})
        src, items, cands, ecache = cache[archivo]
        by_name = {i["name"]: i for i in cands}
        ranks = {"palabras": LE.rank_chunks(pedido, src, items, limit=len(items))}
        if emb_ok:
            lines = src.splitlines()
            texts = [LE.chunk_embed_text(lines, i) for i in cands]
            miss = [t for t in texts if t not in ecache]
            if miss:
                for t, v in zip(miss, E.get_embeddings_batch(miss)):
                    ecache[t] = v
            qv = E.get_embedding(pedido)
            import math
            def cos(a, b):
                return sum(x * y for x, y in zip(a, b)) / ((math.sqrt(sum(x * x for x in a)) or 1) * (math.sqrt(sum(y * y for y in b)) or 1))
            ranks["embeddings"] = [i["name"] for _s, i in sorted(((cos(qv, ecache[t]), i) for t, i in zip(texts, cands)),
                                                                   key=lambda z: -z[0])]
            ranks["combinado"] = LE.rank_chunks_hybrid(pedido, src, items, E.get_embeddings_batch, E.get_embedding, ecache,
                                                       limit=len(items))
        for m, lst in ranks.items():
            top = lst[:2]
            r = res[m][tipo]
            r[0] += 1
            r[1] += 1 if lst and aceptable(by_name[lst[0]], rangos) else 0
            r[2] += 1 if any(aceptable(by_name[t], rangos) for t in top) else 0
            r[3] += 1 if any(aceptable(by_name[t], rangos) for t in lst[:3]) else 0
            if detalle:
                mark = "OK   " if any(aceptable(by_name[t], rangos) for t in top) else "FALLA"
                print("%-5s %-10s %-8s %-18s | %-42s -> %s" % (mark, m, tipo, archivo, pedido, top))
    print("\n== %s ==" % titulo)
    print("%-12s %-24s %-24s" % ("metodo", "concretos", "vagos"))
    for m, d in res.items():
        if d["concreto"][0] + d["vago"][0] == 0 or (m != "palabras" and not emb_ok):
            continue
        c, v = d["concreto"], d["vago"]
        print("%-12s @1 %2d/%2d  @2 %2d/%2d  @3 %2d/%2d     @1 %2d/%2d  @2 %2d/%2d  @3 %2d/%2d" % (m, c[1], c[0], c[2], c[0], c[3], c[0], v[1], v[0], v[2], v[0], v[3], v[0]))


def main():
    detalle = "--detalle" in sys.argv
    try:
        import embeddings as E
        _v, mode = E.get_embedding_with_mode("prueba")
        emb = (E, mode != "hash_fallback")
    except Exception:
        emb = (None, False)
    if not emb[1]:
        print("AVISO: no hay modelo de embeddings real disponible aqui; solo se mide 'palabras'.")
    evaluar(DESARROLLO, "DESARROLLO (mario.py + agar_io.py; puntaje algo inflado, ya los vi)", detalle, emb)
    evaluar(RESERVADO, "RESERVADO (juego_calculadora.py; escritos antes de medir: el numero honesto)", detalle, emb)
    print("\nNota: los trozos aceptables los decidi a mano mirando los archivos. Con muy pocos casos, 1 o 2 aciertos de "
          "diferencia entre metodos es ruido.")


if __name__ == "__main__":
    main()
