# -*- coding: utf-8 -*-
import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ)  # vive en scripts/ pero corre desde la raiz del proyecto
"""Rehace SOVNODE_ESTADO_COMPLETO.docx (con capturas e indice) a partir de SOVNODE_ESTADO_COMPLETO.md.
Uso: python generar_docx_estado.py   (necesita pandoc instalado: https://pandoc.org/installing.html)
Las capturas se escriben en el .md como ![texto](capturas/carpeta/imagen.png) y quedan DENTRO del .docx."""
import json, os, subprocess, sys
AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MD = os.path.join(AQUI, "SOVNODE_ESTADO_COMPLETO.md")
DOCX = os.path.join(AQUI, "SOVNODE_ESTADO_COMPLETO.docx")
FMT = "markdown-yaml_metadata_block-tex_math_dollars-subscript-superscript-raw_tex"   # $0.05 no es formula; ~400 no es subindice


def texto(inl):
    r = ""
    for x in inl:
        t = x["t"]
        if t == "Str": r += x["c"]
        elif t in ("Space", "SoftBreak"): r += " "
        elif t == "Code": r += x["c"][1]
        elif t in ("Emph", "Strong", "Strikeout", "Underline", "SmallCaps"): r += texto(x["c"])
        elif t == "Quoted": r += '"' + texto(x["c"][1]) + '"'
        elif t == "Link": r += texto(x["c"][1])
    return r


def main():
    s = open(MD, encoding="utf-8").read()
    d = json.loads(subprocess.run(["pandoc", MD, "-f", FMT, "-t", "json"], capture_output=True, text=True, check=True).stdout)
    items = [(b["c"][1][0], texto(b["c"][2])) for b in d["blocks"] if b["t"] == "Header" and b["c"][0] == 2]
    indice = "\n## Índice\n\n" + "\n".join("- [%s](#%s)" % (t.replace("[", "(").replace("]", ")"), i) for i, t in items) + "\n\n---\n"
    k = s.find("\n---\n")
    k = k + 5 if k >= 0 else 0
    tmp = os.path.join(AQUI, "_para_word_tmp.md")
    open(tmp, "w", encoding="utf-8").write(s[:k] + indice + s[k:])
    try:
        subprocess.run(["pandoc", tmp, "-f", FMT, "--columns=10", "-o", DOCX, "--resource-path=" + AQUI,
                        "-M", "title=SovNode: estado completo", "-M", "lang=es"], check=True)   # --columns=10: las tablas cortas no se desbordan
    finally:
        try:
            os.replace(tmp, os.path.join(AQUI, "_to_delete", "_para_word_tmp.md"))
        except Exception:
            pass
    print("Listo:", DOCX)


if __name__ == "__main__":
    main()
