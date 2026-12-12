# -*- coding: utf-8 -*-
"""generar_estilos.py -- convierte los temas de Hallmark (github.com/Nutlope/hallmark, MIT) en src/core/estilos/estilos.json (se corre UNA vez).
5-dic-2026: antes leia awesome-design-md (paletas copiadas de marcas reales); ahora Hallmark: 50 temas propios, con palabras clave.
Uso (desde la raiz del proyecto):  python generar_estilos.py [ruta_al_repo_hallmark]
   (git clone --depth 1 https://github.com/Nutlope/hallmark.git  -> luego: python generar_estilos.py hallmark)"""
import os, sys, json, glob, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "src", "core")); sys.path.insert(0, HERE)
import estilos_biblioteca as EB
import hallmark_temas as HT


def main():
    repo = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "hallmark")
    archivos = sorted(glob.glob(os.path.join(repo, "skills", "hallmark", "references", "themes", "*.md")))
    archivos = [f for f in archivos if os.path.basename(f).lower() != "readme.md"]
    if not archivos:
        print("No encontre temas en", repo, "(se esperaba skills/hallmark/references/themes/*.md)"); return 1
    estilos, saltados = [], []
    for f in archivos:
        try:
            e = HT.convertir(open(f, encoding="utf-8", errors="replace").read(), EB.contraste, EB.mejor_sobre, EB.mezcla, EB.luminancia)
        except Exception as ex:
            print("  error en", os.path.basename(f), ex); e = None
        if not e:
            saltados.append(os.path.basename(f)); continue
        estilos.append(e)
    os.makedirs(EB.DIR, exist_ok=True)
    with open(EB.ARCHIVO, "w", encoding="utf-8") as fh:
        json.dump({"fuente": "Nutlope/hallmark (MIT) - temas convertidos a las variables del kit de SovNode", "estilos": estilos}, fh, ensure_ascii=False, indent=1)
    lic = os.path.join(repo, "LICENSE")
    if os.path.isfile(lic):
        shutil.copy2(lic, os.path.join(EB.DIR, "LICENSE_hallmark.txt"))
    claros = sum(1 for e in estilos if e["tono"] == "claro")
    print("Temas: %d (claros %d, oscuros %d). Saltados: %d %s" % (len(estilos), claros, len(estilos) - claros, len(saltados), saltados))
    print("Contrastes corregidos en", sum(1 for e in estilos if e["correcciones"]), "temas. Archivo:", EB.ARCHIVO)
    return 0


if __name__ == "__main__":
    sys.exit(main())
