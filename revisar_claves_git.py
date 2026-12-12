# -*- coding: utf-8 -*-
"""Revisa, ANTES de guardar una version en Git, que ningun archivo que se va a guardar tenga una clave de API escrita.
Mira los archivos que Git guardaria (los que no ignora .gitignore) y busca claves de Anthropic, Google/Gemini, tipo OpenAI y claves privadas.
Nunca muestra la clave: solo el archivo, la linea y los primeros 8 caracteres. Sale con codigo 1 si encuentra alguna (el .bat se detiene).
Uso: python revisar_claves_git.py"""
import os
import re
import subprocess
import sys

RAIZ = os.path.dirname(os.path.abspath(__file__))
CLAVES = [(re.compile(r"sk-ant-[A-Za-z0-9_\-]{20,}"), "clave de Anthropic"),
          (re.compile(r"AIza[0-9A-Za-z_\-]{30,}"), "clave de Google/Gemini"),
          (re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9]{32,}"), "clave tipo OpenAI"),
          (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"), "clave privada")]
MAX_BYTES = 3_000_000


def archivos():
    r = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "-z"], cwd=RAIZ, capture_output=True)
    if r.returncode != 0:
        print("No pude pedirle la lista de archivos a Git: %s" % r.stderr.decode("utf-8", "replace").strip()[:200])
        sys.exit(2)
    return [x for x in r.stdout.decode("utf-8", "replace").split("\0") if x]


def main():
    halladas = []
    lista = archivos()
    for rel in lista:
        ruta = os.path.join(RAIZ, rel)
        try:
            if not os.path.isfile(ruta) or os.path.getsize(ruta) > MAX_BYTES:
                continue
            with open(ruta, "rb") as fh:
                datos = fh.read()
        except OSError:
            continue
        if b"\0" in datos[:2048]:
            continue
        texto = datos.decode("utf-8", "replace")
        for n, linea in enumerate(texto.splitlines(), 1):
            for rx, que in CLAVES:
                m = rx.search(linea)
                if m:
                    halladas.append((rel, n, que, m.group(0)[:8] + "..."))
    print("Archivos revisados: %d" % len(lista))
    if halladas:
        print("\nSE ENCONTRARON CLAVES ESCRITAS. No se guarda nada hasta quitarlas:")
        for rel, n, que, ini in halladas:
            print("  %s (linea %d): %s, empieza por %s" % (rel, n, que, ini))
        print("\nQue hacer: 1) crea una clave nueva y revoca la vieja en la consola del proveedor; 2) quita la clave del archivo\n"
              "(que la lea de una variable de entorno, por ejemplo ANTHROPIC_API_KEY); 3) vuelve a ejecutar esto.")
        return 1
    print("Sin claves escritas en los archivos que se guardarian.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
