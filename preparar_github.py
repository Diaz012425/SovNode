# -*- coding: utf-8 -*-
"""
preparar_github.py -- arma una copia LIMPIA de MonolitoPersonal para subir a GitHub (5-dic-2026).

Reemplaza la logica del viejo "Crear carpeta limpia para GitHub.bat" (que solo excluia por nombre y ya no cubria logs/, resultados de
benchmarks, capturas, plugins instalados, etc.). Ahora es al reves: solo se copia lo que esta en la LISTA DE PERMITIDOS, y dentro de eso
se saltan respaldos, caches y datos del usuario. Al final busca claves de API y datos personales, y si encuentra una clave NO deja la copia
lista (la borra y avisa).

Uso:   python preparar_github.py                 -> copia en  Escritorio\\MonolitoPersonal-GitHub
       python preparar_github.py --simular       -> solo muestra que se copiaria (no escribe nada)
       python preparar_github.py --destino RUTA  -> copia en otra carpeta
       python preparar_github.py --repo RUTA     -> compara con tu clon del repo (si no, busca Documentos\\GitHub\\SovNode
                                                    o baja la version publica con git, si esta instalado)
Al terminar escribe en el Escritorio CAMBIOS_PARA_GITHUB.txt: titulo y descripcion para pegar en GitHub Desktop, y cuanto cambio
(archivos nuevos / cambiados / borrados y lineas) respecto a la version que esta en GitHub. Esos numeros tambien van al CHANGELOG.md.
"""
import argparse
import fnmatch
import os
import re
import shutil
import sys

RAIZ = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------- que SI va (todo lo demas se queda en tu PC)
CARPETAS = ["src", "assets", "docs"]
# 5-dic (pedido de Stephen): solo la ESTRUCTURA de la app. Los benchmarks, la regresion, los tests y sus datos se quedan en tu PC
# (ocupaban espacio y no hacen falta para usar SovNode). runtime_check.py, juego_ayudas.py y ursina_ayudas.py SI van: la app los usa.
ARCHIVOS_RAIZ = ["app.py", "build.py", "requirements.txt", "LICENSE", "README.md", "CHANGELOG.md", "SovNode.spec", "logo.ico", "modelfile",
                 "Iniciar SovNode.bat", "juego_ayudas.py", "ursina_ayudas.py", "runtime_check.py", "sovnode_log_viewer.py",
                 "sovnode_wal_monitor.py", "generar_estilos.py", "verificar_sovnode.py"]
PATRONES_RAIZ = []
RENOMBRAR = {",Iniciar SovNode.bat": "Iniciar SovNode.bat"}   # en tu carpeta el lanzador tiene una coma delante

# ---------------------------------------------------------------- que NO va aunque este dentro de lo permitido
CARPETAS_FUERA = {"__pycache__", "_backups", "_to_delete", ".git", ".vscode", ".idea", "venv", ".venv", "build", "dist", "node_modules",
                  ".pytest_cache", ".mypy_cache"}
CARPETAS_FUERA_PATRON = ["_patch_*", "_deploy_*", "_respaldo*", "* - Copy*", "*_out", "logs", "capturas", "cloud_raw"]
ARCHIVOS_FUERA_PATRON = ["*.pyc", "*.pyo", "*.log", "*.db", "*.db-*", "*.wal", "*.faiss", "*.meta.json", "*.tmp", "*.swp", "*.zip",
                         "*.tgz", "*.tar", "*.gz", "*.exe", "*.jsonl", "Thumbs.db", "desktop.ini", ".DS_Store", "*.orig", "*.new",
                         "*.bak", "*.bak?*", "*.bak_*", "*.pre_*", "*pre_patch*", "*.py.bak*", "*_v[0-9].py.bak", "*.bak[0-9]*",
                         "estado.json"]   # plugins/estado.json = que plugins tiene encendidos el usuario
# los GIF viejos de septiembre muestran la interfaz anterior: no se suben (el README nuevo usa las capturas de docs/capturas_readme/)
ARCHIVOS_FUERA_RUTA = ["docs/showcaseSovnode1.gif", "docs/showcaseSovnode2.gif", "docs/Sovnode UI showcase.gif",
                       "docs/Sovnode improving mario code.gif"]
# Si un archivo trae una clave de API escrita entre comillas (p. ej. API_KEY = "sk-ant-..."), en la COPIA se deja vacia ("") y se avisa.
# Tu archivo original no se toca. Despues de copiar se vuelve a revisar la copia: si queda cualquier clave, la copia se borra.
TOPE_ARCHIVO = 25 * 1024 * 1024   # GitHub rechaza > 100 MB y avisa > 50 MB; nada del codigo deberia pasar de 25

# ---------------------------------------------------------------- revision de secretos y datos personales
CLAVES = [(re.compile(r"sk-ant-[A-Za-z0-9_\-]{20,}"), "clave de Anthropic"),
          (re.compile(r"AIza[0-9A-Za-z_\-]{30,}"), "clave de Google/Gemini"),
          (re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9]{32,}"), "clave tipo OpenAI"),
          (re.compile(r"gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}"), "token de GitHub"),
          (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"), "clave privada")]
PERSONALES = [(re.compile(r"[A-Za-z0-9._%+-]+@gmail\.com"), "correo"),
              (re.compile(r"C:[\\/]+Users[\\/]+[^\\/\s\"']+", re.I), "ruta con tu usuario de Windows")]
EXT_TEXTO = {".py", ".md", ".txt", ".json", ".js", ".css", ".html", ".bat", ".ps1", ".spec", ".toml", ".yaml", ".yml", ".cfg", ".ini", ".svg", ""}

GITIGNORE = """# generado por preparar_github.py
__pycache__/
*.py[co]
venv/
.venv/
build/
dist/
# memoria, indices y registros del usuario
*.db
*.db-*
*.wal
*.faiss
*.meta.json
*.log
*.jsonl
logs/
cloud_raw/
capturas/
arte/
plugins/
projecto/
*_out/
# respaldos de parches
*.bak*
*.pre_*
*.orig
_backups/
_deploy_*/
_patch_*/
# herramientas locales (no van al repo)
Limpiar carpeta de GitHub.bat
Crear carpeta limpia para GitHub.bat
preparar_github.py
bench_*.py
test_*.py
tests/
fixtures/
# lo que deja build.py
*.zip
*.exe
# lo que escribe el modelo
workspace/*
!workspace/.gitkeep
"""


def _fuera(nombre, patrones):
    return any(fnmatch.fnmatch(nombre, p) for p in patrones)


def recorrer(base_raiz=None):
    """Lista (ruta_relativa, tamano) de lo que se copiaria (o, con base_raiz, lo que puede quedarse en esa carpeta)."""
    RAIZ_ = base_raiz or RAIZ
    out = []
    for n in sorted(os.listdir(RAIZ_)):
        p = os.path.join(RAIZ_, n)
        if os.path.isfile(p) and (n in ARCHIVOS_RAIZ or n in RENOMBRAR or n in RENOMBRAR.values() or _fuera(n, PATRONES_RAIZ)) \
                and not _fuera(n, ARCHIVOS_FUERA_PATRON):
            out.append((n, os.path.getsize(p)))
    for c in CARPETAS:
        base = os.path.join(RAIZ_, c)
        if not os.path.isdir(base):
            continue
        for d, subdirs, archivos in os.walk(base):
            subdirs[:] = sorted(s for s in subdirs if s not in CARPETAS_FUERA and not _fuera(s, CARPETAS_FUERA_PATRON)
                                and not os.path.islink(os.path.join(d, s)))
            for a in sorted(archivos):
                p = os.path.join(d, a)
                rel = os.path.relpath(p, RAIZ_).replace("\\", "/")
                if os.path.islink(p) or _fuera(a, ARCHIVOS_FUERA_PATRON) or rel in ARCHIVOS_FUERA_RUTA:
                    continue
                out.append((rel, os.path.getsize(p)))
    return out


def revisar(lista, base):
    """Busca claves (bloquean) y datos personales (solo avisan) en los archivos de texto."""
    claves, personales = [], {}
    for rel, tam in lista:
        if os.path.splitext(rel)[1].lower() not in EXT_TEXTO or tam > 3_000_000:
            continue
        try:
            t = open(os.path.join(base, rel), encoding="utf-8", errors="ignore").read()
        except OSError:
            continue
        for rx, que in CLAVES:
            for m in rx.finditer(t):
                claves.append((rel, que, m.group(0)[:10] + "..."))
        for rx, que in PERSONALES:
            n = len(rx.findall(t))
            if n:
                personales.setdefault(que, []).append((rel, n))
    return claves, personales


_CLAVE_ENTRE_COMILLAS = re.compile(r"""(["'])(?:sk-ant-[A-Za-z0-9_\-]{20,}|AIza[0-9A-Za-z_\-]{30,}|sk-(?:proj-)?[A-Za-z0-9]{32,})\1""")


def vaciar_claves(ruta):
    """En la copia: "sk-ant-..." -> "" (mismo tipo de comillas). Devuelve cuantas se vaciaron."""
    try:
        t = open(ruta, encoding="utf-8").read()
    except (OSError, UnicodeDecodeError):
        return 0
    t2, n = _CLAVE_ENTRE_COMILLAS.subn(lambda m: m.group(1) * 2, t)
    if n:
        with open(ruta, "w", encoding="utf-8", newline="") as fh:
            fh.write(t2)
    return n


def imagenes_que_faltan():
    """Rutas de imagenes que el README usa (src="..." o ![](...)) y que no estan en la carpeta."""
    try:
        t = open(os.path.join(RAIZ, "README.md"), encoding="utf-8").read()
    except OSError:
        return []
    rutas = re.findall(r'src="([^"]+)"', t) + re.findall(r"!\[[^\]]*\]\(([^)\s]+)\)", t)
    out = []
    for r in rutas:
        if r.startswith(("http://", "https://")):
            continue
        if not os.path.isfile(os.path.join(RAIZ, r.replace("%20", " "))):
            out.append(r)
    return out


# ---------------------------------------------------------------- cuanto cambio respecto a GitHub
URL_REPO = "https://github.com/Diaz012425/SovNode.git"
EXT_LINEAS = {".py", ".js", ".css", ".html", ".md", ".json", ".txt", ".bat", ".spec", ".svg", ".toml", ".yml", ".yaml", ".ps1"}


def buscar_repo(ruta=None):
    """Carpeta con la version de GitHub: la que se pase, el clon de GitHub Desktop, o una copia bajada con git a una carpeta temporal."""
    cands = [ruta] if ruta else []
    casa = os.path.expanduser("~")
    cands += [os.path.join(casa, "Documents", "GitHub", "SovNode"), os.path.join(casa, "Documentos", "GitHub", "SovNode"),
              os.path.join(casa, "OneDrive", "Documents", "GitHub", "SovNode"), os.path.join(casa, "OneDrive", "Documentos", "GitHub", "SovNode")]
    for c in cands:
        if c and os.path.isdir(c) and os.listdir(c):
            return c, False
    if shutil.which("git"):
        import subprocess
        import tempfile
        tmp = os.path.join(tempfile.gettempdir(), "sovnode_github_publico")
        shutil.rmtree(tmp, ignore_errors=True)
        try:
            r = subprocess.run(["git", "clone", "-q", "--depth", "1", URL_REPO, tmp], capture_output=True, text=True, timeout=120)
            if r.returncode == 0:
                return tmp, True
        except Exception:
            pass
    return None, False


def _lineas(ruta):
    try:
        with open(ruta, encoding="utf-8", errors="ignore") as fh:
            return fh.read().splitlines()
    except OSError:
        return []


def comparar(viejo, nuevo):
    """Archivos nuevos/cambiados/borrados y lineas agregadas/quitadas (las lineas se cuentan por contenido: es una aproximacion)."""
    from collections import Counter

    def mapa(base):
        out = {}
        for d, subdirs, archivos in os.walk(base):
            subdirs[:] = [x for x in subdirs if x != ".git"]
            for a in archivos:
                p = os.path.join(d, a)
                out[os.path.relpath(p, base).replace("\\", "/")] = p
        return out
    v, n = mapa(viejo), mapa(nuevo)
    nuevos = sorted(set(n) - set(v))
    borrados = sorted(set(v) - set(n))
    cambiados, mas, menos, por_archivo = [], 0, 0, []
    for r in sorted(set(v) & set(n)):
        with open(v[r], "rb") as f1, open(n[r], "rb") as f2:
            if f1.read() == f2.read():
                continue
        cambiados.append(r)
        if os.path.splitext(r)[1].lower() in EXT_LINEAS:
            a, b = Counter(_lineas(v[r])), Counter(_lineas(n[r]))
            mm, ll = sum((b - a).values()), sum((a - b).values())
            mas += mm; menos += ll
            por_archivo.append((mm + ll, r, mm, ll))
    for r in nuevos:
        if os.path.splitext(r)[1].lower() in EXT_LINEAS:
            k = len(_lineas(n[r])); mas += k; por_archivo.append((k, r, k, 0))
    for r in borrados:
        if os.path.splitext(r)[1].lower() in EXT_LINEAS:
            k = len(_lineas(v[r])); menos += k; por_archivo.append((k, r, 0, k))
    por_archivo.sort(reverse=True)
    return {"nuevos": nuevos, "cambiados": cambiados, "borrados": borrados, "mas": mas, "menos": menos, "top": por_archivo[:12]}


def texto_cambios(c, fecha_vieja):
    tabla = ("| | |\n|---|---|\n| Files added | %d |\n| Files changed | %d |\n| Files removed | %d |\n"
             "| Lines added (approx.) | +%s |\n| Lines removed (approx.) | -%s |\n" % (
                 len(c["nuevos"]), len(c["cambiados"]), len(c["borrados"]), format(c["mas"], ","), format(c["menos"], ",")))
    return "**Size of this update** (compared with the version on GitHub%s):\n\n%s" % (fecha_vieja, tabla)


def escribir_resumen(destino, c, fecha_vieja):
    """CAMBIOS_PARA_GITHUB.txt en el Escritorio (junto a la copia), listo para pegar en GitHub Desktop."""
    ruta = os.path.join(os.path.dirname(destino), "CAMBIOS_PARA_GITHUB.txt")
    lineas = ["TITULO (Summary en GitHub Desktop):",
              "SovNode December update: project lane, web kit, Arte, plugins, Hallmark styles",
              "",
              "DESCRIPCION (Description en GitHub Desktop):",
              "Big update since the September version. Full list in CHANGELOG.md.",
              "- One-call project lane with automatic run/render checks and a single targeted fix call",
              "- Web kit (tested CSS/JS components, themes with checked contrast), tailored per page",
              "- 50 style themes adapted from Hallmark (MIT), chosen by what the page is about",
              "- Arte gallery, declarative plugins (Claude-format skills from GitHub), redesigned settings",
              "- Chat box: queue messages while it works, Enter to send, drop files anywhere, per-chat folders",
              "- Full English mode, measurement tools (regression suite, Exercism harness, page bench)",
              "- README rewritten: cloud engine with your own API key; only measured numbers",
              ""]
    if c:
        lineas += ["Tamaño del cambio (frente a GitHub%s): %d archivos nuevos, %d cambiados, %d borrados; lineas +%s / -%s (aprox.)" % (
            fecha_vieja, len(c["nuevos"]), len(c["cambiados"]), len(c["borrados"]), format(c["mas"], ","), format(c["menos"], ",")), "",
            "Los archivos que mas cambiaron:"]
        lineas += ["   +%-7s -%-7s %s" % (format(m, ","), format(l, ","), r) for _, r, m, l in c["top"]]
        if c["borrados"]:
            lineas += ["", "Se borran del repo (ya no se usan o no deben estar):"] + ["   " + r for r in c["borrados"][:40]]
    else:
        lineas += ["(No encontre la version de GitHub para comparar: clona el repo con GitHub Desktop y vuelve a correr esto.)"]
    with open(ruta, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lineas) + "\n")
    return ruta


SIEMPRE_QUEDAN = {".gitignore", ".gitattributes", "workspace/.gitkeep", "Limpiar carpeta de GitHub.bat"}   # el .bat puede estar corriendo desde aqui


def limpiar(carpeta, simular=False):
    """Saca de una carpeta para GitHub todo lo que NO deberia subirse (logs, memoria, indices, __pycache__, respaldos, archivos
    sueltos...). No borra: lo MUEVE a Escritorio\\SovNode-quitados-<fecha>, con las mismas rutas, por si algo hacia falta.
    La carpeta .git (historia del repo) no se toca nunca. Tambien vacia claves de API escritas en el codigo."""
    import time
    carpeta = os.path.abspath(carpeta)
    if not os.path.isdir(carpeta):
        print("No existe la carpeta:", carpeta); return 2
    if os.path.normcase(carpeta) == os.path.normcase(RAIZ):
        print("Eso es tu carpeta de trabajo (MonolitoPersonal), no la de GitHub: no se limpia."); return 2
    quedan = {r for r, _ in recorrer(carpeta)} | SIEMPRE_QUEDAN
    sacar = []
    for d, subdirs, archivos in os.walk(carpeta):
        subdirs[:] = [x for x in subdirs if x != ".git"]
        for a in archivos:
            p = os.path.join(d, a)
            rel = os.path.relpath(p, carpeta).replace("\\", "/")
            if rel not in quedan:
                sacar.append(rel)
    print("Carpeta: %s" % carpeta)
    print("Archivos que se quedan: %d" % len(quedan & {r for r, _ in recorrer(carpeta)}))
    print("Archivos que se sacan: %d" % len(sacar))
    for r in sacar[:40]:
        print("   - " + r)
    if len(sacar) > 40:
        print("   ... y %d mas" % (len(sacar) - 40))
    claves, _ = revisar(recorrer(carpeta), carpeta)
    if claves:
        print("Claves de API escritas en: %s" % ", ".join(sorted({r for r, _, _ in claves})))
    if simular:
        print("\n(simulacion: no se movio nada)"); return 0
    if sacar:
        papelera = os.path.join(os.path.expanduser("~"), "Desktop", "SovNode-quitados-" + time.strftime("%Y%m%d-%H%M%S"))
        for r in sacar:
            dst = os.path.join(papelera, r)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.move(os.path.join(carpeta, r), dst)
        # carpetas que quedaron vacias (menos .git y workspace)
        for d, subdirs, archivos in os.walk(carpeta, topdown=False):
            if ".git" in os.path.relpath(d, carpeta).split(os.sep) or d == carpeta:
                continue
            if not os.listdir(d) and os.path.basename(d) != "workspace":
                os.rmdir(d)
        print("\nMovidos a: %s  (revisalo y borralo cuando quieras)" % papelera)
    n = sum(vaciar_claves(os.path.join(carpeta, r)) for r in sorted({r for r, _, _ in claves}))
    if n:
        print("Claves vaciadas: %d" % n)
    if not os.path.isfile(os.path.join(carpeta, "workspace", ".gitkeep")):
        os.makedirs(os.path.join(carpeta, "workspace"), exist_ok=True)
        open(os.path.join(carpeta, "workspace", ".gitkeep"), "w").close()
    restan, _ = revisar(recorrer(carpeta), carpeta)
    print("Revision final: %s" % ("SIN claves" if not restan else "OJO, quedan claves en " + ", ".join(sorted({r for r, _, _ in restan}))))
    return 0 if not restan else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--simular", action="store_true")
    ap.add_argument("--repo", default=None)
    ap.add_argument("--limpiar", default=None, metavar="CARPETA", help="saca de esa carpeta lo que no debe ir a GitHub")
    ap.add_argument("--destino", default=os.path.join(os.path.expanduser("~"), "Desktop", "MonolitoPersonal-GitHub"))
    a = ap.parse_args()
    if a.limpiar:
        return limpiar(a.limpiar, a.simular)
    destino = os.path.abspath(a.destino)
    if os.path.commonpath([destino, RAIZ]) == RAIZ and not a.simular:
        print("El destino no puede estar dentro de MonolitoPersonal."); return 2

    lista = recorrer()
    grandes = [(r, t) for r, t in lista if t > TOPE_ARCHIVO]
    lista = [(r, t) for r, t in lista if t <= TOPE_ARCHIVO]
    total = sum(t for _, t in lista)
    print("Archivos a subir: %d  (%.1f MB)" % (len(lista), total / 1e6))
    for r, t in sorted(lista, key=lambda x: -x[1])[:12]:
        print("   %8.0f KB  %s" % (t / 1024, r))
    if grandes:
        print("Saltados por pesar mas de 25 MB:", ", ".join(r for r, _ in grandes))

    claves, personales = revisar(lista, RAIZ)
    if claves:
        print("\nOJO: estos archivos tienen una CLAVE escrita dentro. En la copia se deja vacia; tu archivo no se toca:")
        for r, q in sorted({(r, q) for r, q, _ in claves}):
            print("   %s -> %s" % (r, q))
        print("   Recomendado: que ese archivo lea la clave de una variable de entorno, y no tenerla escrita en texto.")
    else:
        print("\nClaves de API: ninguna encontrada.")
    for que, arch in personales.items():
        print("Aviso: %s en %d archivo(s), por ejemplo %s. Revisa si te importa que se vea." % (
            que, len(arch), ", ".join("%s (%d)" % x for x in arch[:4])))

    faltan = imagenes_que_faltan()
    if faltan:
        print("\nAVISO: el README muestra imagenes que todavia no existen (saldrian rotas en GitHub):")
        for f in faltan:
            print("   " + f)
    if a.simular:
        print("\n(simulacion: no se escribio nada)"); return 0
    if os.path.isdir(destino):   # la copia se rehace entera (lo borrado en tu carpeta desaparece aqui), PERO .git se conserva
        for n in os.listdir(destino):
            if n == ".git":
                continue
            q = os.path.join(destino, n)
            shutil.rmtree(q) if os.path.isdir(q) and not os.path.islink(q) else os.remove(q)
    for rel, _ in lista:
        dst = os.path.join(destino, RENOMBRAR.get(rel, rel))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(os.path.join(RAIZ, rel), dst)
    vaciadas = sum(vaciar_claves(os.path.join(destino, RENOMBRAR.get(r, r))) for r in sorted({r for r, _, _ in claves}))
    quedan, _ = revisar([(RENOMBRAR.get(r, r), t) for r, t in lista], destino)
    if quedan:
        shutil.rmtree(destino, ignore_errors=True)
        print("\n*** ALTO: la copia todavia tenia algo parecido a una clave (%s). Se borro la copia; no subas nada:" % len(quedan))
        for r, q, _ in quedan:
            print("   %s -> %s" % (r, q))
        return 1
    if vaciadas:
        print("Claves vaciadas en la copia: %d. Revisada otra vez: limpia." % vaciadas)
    os.makedirs(os.path.join(destino, "workspace"), exist_ok=True)
    open(os.path.join(destino, "workspace", ".gitkeep"), "w").close()
    with open(os.path.join(destino, ".gitignore"), "w", encoding="utf-8") as fh:
        fh.write(GITIGNORE)
    # ---- cuanto cambio respecto a GitHub
    c, fecha = None, ""
    repo, temporal = buscar_repo(a.repo)
    if repo:
        try:
            c = comparar(repo, destino)
            if shutil.which("git"):
                import subprocess
                r = subprocess.run(["git", "-C", repo, "log", "-1", "--format=%cd", "--date=short"], capture_output=True, text=True, timeout=20)
                fecha = (", last commit " + r.stdout.strip()) if r.returncode == 0 and r.stdout.strip() else ""
        except Exception as ex:
            print("No pude comparar con GitHub:", ex)
        if temporal:
            shutil.rmtree(repo, ignore_errors=True)
    cl = os.path.join(destino, "CHANGELOG.md")
    if os.path.isfile(cl):
        t = open(cl, encoding="utf-8").read()
        t = t.replace("<!-- ESTADISTICAS -->", texto_cambios(c, fecha) if c else "")
        open(cl, "w", encoding="utf-8").write(t)
    res = escribir_resumen(destino, c, fecha)
    if c:
        print("\nComparado con GitHub%s: %d nuevos, %d cambiados, %d borrados, lineas +%s / -%s (aprox.)" % (
            fecha, len(c["nuevos"]), len(c["cambiados"]), len(c["borrados"]), format(c["mas"], ","), format(c["menos"], ",")))
    print("Titulo y descripcion para GitHub Desktop: %s" % res)
    print("\nListo: %s" % destino)
    return 0


if __name__ == "__main__":
    sys.exit(main())
