# -*- coding: utf-8 -*-
"""plugins_sov.py -- Sistema de plugins de SovNode (4-dic-2026).

Un plugin es una CARPETA con plugin.json (+ instrucciones.md y archivos de apoyo). Es DECLARATIVO: texto y archivos, nunca codigo que
SovNode ejecute (por eso se puede instalar desde GitHub sin darle control de tu PC):
  - tipo "skill": cuando el pedido contiene alguna de sus palabras, sus instrucciones se agregan al pedido que ve el modelo.
  - tipo "kit"  : archivos de apoyo (js/css/imagenes) que el carril de proyecto copia al workspace.
  - "incluido" + "gestionado_por": capacidades que SovNode ya trae y maneja su propio codigo (kit de plataformas, sprites, estilos);
    aqui solo se listan y se pueden encender/apagar.
Instalados por el usuario: <raiz>/plugins/<id>/ ; incluidos: src/core/plugins_incluidos/<id>/ ; estado: <raiz>/plugins/estado.json.
Nada de esto depende de la interfaz."""
from __future__ import annotations

import io
import json
import os
import re
import shutil
import urllib.request
import zipfile
from typing import Dict, List, Optional, Tuple
from urllib.parse import urlparse

ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{1,39}$")
EXT_OK = {".json", ".md", ".txt", ".js", ".css", ".html", ".svg", ".png", ".jpg", ".jpeg", ".gif", ".webp", ".mp3", ".wav", ".ogg"}
MAX_ZIP = 5 * 1024 * 1024          # descarga maxima
MAX_DESCOMPRIMIDO = 15 * 1024 * 1024
MAX_ARCHIVOS = 200
MAX_INSTR = 8000                   # caracteres de instrucciones por plugin
MAX_BLOQUE = 12000                 # caracteres totales inyectados por pedido
TIPOS = ("skill", "kit")


def _aqui() -> str:
    return os.path.dirname(os.path.abspath(__file__))


def carpeta_plugins() -> str:
    env = os.environ.get("SOVNODE_PLUGINS_DIR", "").strip()
    return env or os.path.join(os.path.dirname(os.path.dirname(_aqui())), "plugins")


def carpeta_incluidos() -> str:
    return os.path.join(_aqui(), "plugins_incluidos")


# ----------------------------------------------------------------------------------------------- manifiesto
def validar_manifiesto(d) -> List[str]:
    e: List[str] = []
    if not isinstance(d, dict):
        return ["plugin.json no es un objeto JSON"]
    if not ID_RE.match(str(d.get("id", ""))):
        e.append("id invalido (minusculas, numeros, - o _; 2 a 40 caracteres)")
    for k in ("nombre", "descripcion"):
        if not isinstance(d.get(k), str) or not d.get(k, "").strip():
            e.append("falta '%s'" % k)
    if d.get("tipo") not in TIPOS:
        e.append("tipo debe ser uno de %s" % ", ".join(TIPOS))
    pal = d.get("palabras", [])
    if not isinstance(pal, list) or not all(isinstance(p, str) and 2 <= len(p) <= 40 for p in pal):
        e.append("'palabras' debe ser una lista de textos de 2 a 40 caracteres")
    if d.get("tipo") == "skill" and not d.get("gestionado_por") and not d.get("instrucciones"):
        e.append("un skill necesita 'instrucciones' (archivo .md)")
    for k in ("instrucciones",):
        v = d.get(k)
        if v is not None and (not isinstance(v, str) or not _ruta_segura(v)):
            e.append("'%s' debe ser una ruta relativa dentro del plugin" % k)
    arch = d.get("archivos", [])
    if not isinstance(arch, list) or not all(isinstance(a, str) and _ruta_segura(a) for a in arch):
        e.append("'archivos' debe ser una lista de rutas relativas dentro del plugin")
    return e


def _ruta_segura(r: str) -> bool:
    if not r or r.startswith(("/", "\\")) or re.match(r"^[A-Za-z]:", r):
        return False
    return ".." not in r.replace("\\", "/").split("/") and os.path.splitext(r)[1].lower() in EXT_OK


# ----------------------------------------------------------------------------------------------- estado
def _estado_path() -> str:
    return os.path.join(carpeta_plugins(), "estado.json")


def _leer_estado() -> Dict:
    try:
        with open(_estado_path(), encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _guardar_estado(d: Dict) -> None:
    os.makedirs(carpeta_plugins(), exist_ok=True)
    tmp = _estado_path() + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(tmp, _estado_path())


def _leer_manifiesto(carpeta: str) -> Optional[Dict]:
    try:
        with open(os.path.join(carpeta, "plugin.json"), encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError):
        return None
    return d if not validar_manifiesto(d) else None


# ----------------------------------------------------------------------------------------------- listado
def listar() -> List[Dict]:
    """Todos los plugins validos (incluidos primero). Cada uno: manifiesto + 'carpeta', 'incluido', 'activo'."""
    est, out, vistos = _leer_estado(), [], set()
    for base, inc in ((carpeta_incluidos(), True), (carpeta_plugins(), False)):
        try:
            nombres = sorted(os.listdir(base))
        except OSError:
            continue
        for n in nombres:
            c = os.path.join(base, n)
            if not os.path.isdir(c):
                continue
            m = _leer_manifiesto(c)
            if not m or m["id"] in vistos or (not inc and m["id"] != n):
                continue
            vistos.add(m["id"])
            m = dict(m)
            m["carpeta"], m["incluido"] = c, inc
            m["activo"] = bool(est.get(m["id"], {}).get("activo", m.get("activo_por_defecto", True)))
            out.append(m)
    return out


def activo(pid: str, defecto: bool = True) -> bool:
    """¿Esta encendido el plugin? (para el codigo de SovNode que quiera respetar el interruptor)."""
    for p in listar():
        if p["id"] == pid:
            return p["activo"]
    return defecto


def poner_activo(pid: str, valor: bool) -> bool:
    if not any(p["id"] == pid for p in listar()):
        return False
    est = _leer_estado()
    est.setdefault(pid, {})["activo"] = bool(valor)
    _guardar_estado(est)
    return True


# ----------------------------------------------------------------------------------------------- uso en un pedido
def _norm(t: str) -> str:
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", str(t or "")) if unicodedata.category(c) != "Mn").lower()


def activos_para(pedido: str) -> List[Dict]:
    t = _norm(pedido)
    return [p for p in listar() if p["activo"] and not p.get("gestionado_por") and p.get("tipo") == "skill"
            and any(_norm(w) in t for w in p.get("palabras", []))]


def bloque_para(pedido: str) -> Tuple[str, List[str]]:
    """Texto de instrucciones de los plugins que aplican a este pedido + sus nombres. ('', []) si ninguno."""
    partes, nombres, total = [], [], 0
    for p in activos_para(pedido):
        try:
            with open(os.path.join(p["carpeta"], p["instrucciones"]), encoding="utf-8") as f:
                txt = f.read(MAX_INSTR).strip()
        except (OSError, KeyError):
            continue
        if not txt or total + len(txt) > MAX_BLOQUE:
            continue
        partes.append("PLUGIN %s:\n%s" % (p["nombre"], txt))
        nombres.append(p["nombre"])
        total += len(txt)
    if not partes:
        return "", []
    return "\n\n[PLUGINS ACTIVOS: %s]\n```txt\n%s\n```" % (", ".join(nombres), "\n\n".join(partes)), nombres


# ----------------------------------------------------------------------------------------------- instalar
def url_github(url: str) -> Optional[Tuple[str, str]]:
    """'https://github.com/dueno/repo' (o 'dueno/repo') -> (dueno, repo). Solo github.com."""
    u = (url or "").strip().rstrip("/")
    if re.fullmatch(r"[\w.-]+/[\w.-]+", u):
        o, r = u.split("/")
    else:
        pu = urlparse(u)
        if pu.scheme != "https" or pu.netloc.lower() not in ("github.com", "www.github.com"):
            return None
        partes = [x for x in pu.path.split("/") if x]
        if len(partes) < 2:
            return None
        o, r = partes[0], partes[1]
    r = r[:-4] if r.endswith(".git") else r
    return (o, r) if re.fullmatch(r"[\w.-]+", o) and re.fullmatch(r"[\w.-]+", r) else None


def descargar_github(url: str, timeout: int = 20) -> Tuple[Optional[bytes], str]:
    """Baja el zip del repositorio (rama por defecto). (bytes, '') o (None, motivo). Maximo 5 MB."""
    par = url_github(url)
    if not par:
        return None, "Solo se aceptan direcciones de github.com (https://github.com/usuario/repositorio)."
    dest = "https://codeload.github.com/%s/%s/zip/HEAD" % par
    try:
        req = urllib.request.Request(dest, headers={"User-Agent": "SovNode-plugins"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            datos = r.read(MAX_ZIP + 1)
    except Exception as ex:
        return None, "No pude descargarlo: %s" % ex
    if len(datos) > MAX_ZIP:
        return None, "El repositorio pesa mas de 5 MB; un plugin no deberia."
    return datos, ""


def _raiz_plugin(nombres: List[str]) -> Optional[str]:
    """Carpeta (dentro del zip) donde esta plugin.json: en la raiz o dentro de una sola carpeta."""
    for n in nombres:
        if n == "plugin.json":
            return ""
    cands = [n[: -len("plugin.json")] for n in nombres if n.endswith("/plugin.json") and n.count("/") <= 1]
    return cands[0] if len(cands) == 1 else None


def revisar(zbytes: bytes) -> Tuple[Optional[Dict], List[str], List[str]]:
    """Mira el zip SIN instalar nada. Devuelve (manifiesto, archivos_que_se_copiarian, problemas). Con problemas no se instala."""
    prob: List[str] = []
    try:
        z = zipfile.ZipFile(io.BytesIO(zbytes))
    except zipfile.BadZipFile:
        return None, [], ["no es un zip valido"]
    infos = [i for i in z.infolist() if not i.is_dir()]
    if len(infos) > MAX_ARCHIVOS:
        return None, [], ["demasiados archivos (%d)" % len(infos)]
    if sum(i.file_size for i in infos) > MAX_DESCOMPRIMIDO:
        return None, [], ["pesa demasiado descomprimido"]
    raiz = _raiz_plugin([i.filename for i in infos])
    if raiz is None:
        return None, [], ["no encontre plugin.json (debe estar en la raiz del repositorio)"]
    try:
        man = json.loads(z.read(raiz + "plugin.json").decode("utf-8"))
    except Exception:
        return None, [], ["plugin.json no se puede leer"]
    prob += validar_manifiesto(man)
    archivos = []
    for i in infos:
        if not i.filename.startswith(raiz):
            continue
        rel = i.filename[len(raiz):]
        partes = rel.replace("\\", "/").split("/")
        if ".." in partes:
            prob.append("%s: ruta no permitida" % rel)
            continue
        if any(x.startswith(".") for x in partes) or partes[-1].upper().startswith(("LICENSE", "README", "NOTICE", "CHANGELOG")):
            continue            # archivos ocultos del repo y documentos habituales: se ignoran, no se copian
        if (i.external_attr >> 16) & 0o170000 == 0o120000:
            prob.append("%s es un enlace simbolico" % rel)
        elif os.path.splitext(rel)[1].lower() not in EXT_OK:
            prob.append("%s: tipo de archivo no permitido (los plugins no pueden traer codigo ejecutable)" % rel)
        elif not _ruta_segura(rel):
            prob.append("%s: ruta no permitida" % rel)
        else:
            archivos.append(rel)
    if isinstance(man, dict) and man.get("gestionado_por"):
        prob.append("'gestionado_por' solo lo pueden usar los plugins incluidos")
    return (man if isinstance(man, dict) else None), archivos, prob


def instalar(zbytes: bytes) -> Tuple[bool, str, str]:
    """Instala un zip ya revisado en <raiz>/plugins/<id>/. (ok, mensaje, id). No pisa incluidos; si ya existe, actualiza."""
    man, archivos, prob = revisar(zbytes)
    if prob or not man:
        return False, "No se instalo: " + "; ".join(prob or ["plugin invalido"]), ""
    pid = man["id"]
    if any(p["id"] == pid and p["incluido"] for p in listar()):
        return False, "Ya hay un plugin incluido con el id '%s'." % pid, ""
    z = zipfile.ZipFile(io.BytesIO(zbytes))
    raiz = _raiz_plugin([i.filename for i in z.infolist() if not i.is_dir()]) or ""
    destino = os.path.join(carpeta_plugins(), pid)
    tmp = destino + ".nuevo"
    shutil.rmtree(tmp, ignore_errors=True)
    for rel in archivos:
        d = os.path.realpath(os.path.join(tmp, rel))
        if not d.startswith(os.path.realpath(tmp) + os.sep):
            shutil.rmtree(tmp, ignore_errors=True)
            return False, "No se instalo: ruta sospechosa %s" % rel, ""
        os.makedirs(os.path.dirname(d), exist_ok=True)
        with open(d, "wb") as f:
            f.write(z.read(raiz + rel))
    shutil.rmtree(destino, ignore_errors=True)
    os.replace(tmp, destino)
    return True, "Instalado: %s" % man["nombre"], pid


def quitar(pid: str) -> bool:
    """Borra un plugin INSTALADO (los incluidos solo se apagan)."""
    if not ID_RE.match(pid or ""):
        return False
    for p in listar():
        if p["id"] == pid and not p["incluido"]:
            shutil.rmtree(p["carpeta"], ignore_errors=True)
            est = _leer_estado()
            est.pop(pid, None)
            _guardar_estado(est)
            return True
    return False


# ================================================================================================ FORMATO REAL (plugins de Claude)
# 4-dic-2026. Repos con .claude-plugin/plugin.json y skills/<nombre>/SKILL.md (Unity, Meshy, Superpowers, los de Anthropic...).
# SovNode copia SOLO texto (.md .txt .json) e imagenes; los scripts, hooks, servidores MCP y ejecutables NO se copian ni se ejecutan:
# se listan como "no soportado". Un "skill" = archivo .md con frontmatter name + description (SKILL.md o sus referencias, como Unity).
MAX_ZIP_REPO = 25 * 1024 * 1024
MAX_TEXTO_PLUGIN = 20 * 1024 * 1024
EXT_COPIA = {".md", ".txt", ".json", ".svg", ".png", ".jpg", ".jpeg", ".webp"}
MAX_SKILL_CHARS = 9000
_CATALOGO = os.path.join(_aqui(), "plugins_catalogo.json")


def leer_frontmatter(txt: str) -> Tuple[Dict[str, str], str]:
    """--- name: x / description: y (incl. bloques >- y |) --- -> ({name, description, ...}, cuerpo). Sin dependencias."""
    if not txt.startswith("---"):
        return {}, txt
    fin = txt.find("\n---", 3)
    if fin < 0:
        return {}, txt
    cab, cuerpo = txt[3:fin], txt[fin + 4:].lstrip("\n")
    d: Dict[str, str] = {}
    clave, bloque = None, []
    for linea in cab.splitlines():
        m = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", linea)
        if m and not linea.startswith((" ", "\t")):
            if clave and bloque:
                d[clave] = " ".join(x.strip() for x in bloque if x.strip())
            clave, valor, bloque = m.group(1), m.group(2).strip(), []
            if valor in (">-", ">", "|", "|-", ">+", "|+"):
                continue
            d[clave] = valor.strip().strip('"').strip("'")
            clave = None if valor else clave
        elif clave:
            bloque.append(linea)
    if clave and bloque:
        d[clave] = " ".join(x.strip() for x in bloque if x.strip())
    return d, cuerpo


def _zip_raiz(z: zipfile.ZipFile) -> str:
    n = [i.filename for i in z.infolist()]
    pri = n[0].split("/")[0] + "/" if n else ""
    return pri if pri and all(x.startswith(pri) for x in n) else ""


def marketplace(zbytes: bytes) -> List[Dict]:
    """Si el repo es un catalogo (.claude-plugin/marketplace.json), sus plugins con fuente LOCAL: [{name, description, subdir}]."""
    try:
        z = zipfile.ZipFile(io.BytesIO(zbytes))
        r = _zip_raiz(z)
        d = json.loads(z.read(r + ".claude-plugin/marketplace.json").decode("utf-8"))
    except Exception:
        return []
    out = []
    for p in d.get("plugins", []) or []:
        src = p.get("source")
        if isinstance(src, str) and src.startswith("./"):
            out.append({"name": p.get("name", ""), "description": p.get("description", ""), "subdir": src[2:].strip("/")})
    return out


def revisar_claude(zbytes: bytes, subdir: str = "") -> Tuple[Optional[Dict], List[str]]:
    """Mira un repo en formato de plugin de Claude SIN instalar. (info, problemas). info: nombre, descripcion, version, autor,
    palabras, unidades [{nombre, descripcion, ruta}], copiar [rutas], no_soportado [textos], omitidos (n archivos que no se copian)."""
    try:
        z = zipfile.ZipFile(io.BytesIO(zbytes))
    except zipfile.BadZipFile:
        return None, ["no es un zip valido"]
    r = _zip_raiz(z)
    sub = subdir.strip("/")
    if sub and (".." in sub.split("/") or not re.fullmatch(r"[\w./-]+", sub)):
        return None, ["subcarpeta invalida"]
    base = r + (sub + "/" if sub else "")
    infos = [i for i in z.infolist() if not i.is_dir() and i.filename.startswith(base)]
    if not infos:
        return None, ["no encontre la carpeta del plugin en el repositorio"]
    man = {}
    try:
        man = json.loads(z.read(base + ".claude-plugin/plugin.json").decode("utf-8"))
    except Exception:
        man = {}
    if not man and not any(i.filename[len(base):].startswith("skills/") for i in infos):
        if marketplace(zbytes):
            return None, ["es un catalogo con varios plugins: elige uno"]
        return None, ["no parece un plugin de Claude (falta .claude-plugin/plugin.json o la carpeta skills/)"]
    copiar, unidades, omitidos, total = [], [], 0, 0
    no_sop = set()
    for i in infos:
        rel = i.filename[len(base):]
        partes = rel.split("/")
        if ".." in partes or rel.startswith("/") or (i.external_attr >> 16) & 0o170000 == 0o120000:
            return None, ["%s: ruta o enlace no permitido" % rel]
        if rel == ".mcp.json":
            no_sop.add("servidores MCP (.mcp.json)")
        elif rel.startswith("hooks/"):
            no_sop.add("hooks (comandos automaticos)")
        elif rel.startswith("bin/"):
            no_sop.add("ejecutables (bin/)")
        elif rel.startswith(("commands/", "agents/")):
            no_sop.add("comandos y agentes de Claude Code")
        ext = os.path.splitext(rel)[1].lower()
        oculto = partes[0] != ".claude-plugin" and any(x.startswith(".") for x in partes)   # .mcp.json, .github/, .gitignore...
        if ext not in EXT_COPIA or oculto or partes[0] in ("hooks", "bin", "commands", "agents"):
            omitidos += 1
            if ext in (".py", ".sh", ".js", ".mjs", ".ts", ".ps1", ".bat", ".exe", ".cs"):
                no_sop.add("scripts (%s)" % ext)
            continue
        total += i.file_size
        if total > MAX_TEXTO_PLUGIN:
            return None, ["el plugin tiene demasiado texto (mas de 20 MB)"]
        copiar.append(rel)
        if partes[0] == "skills" and ext == ".md":
            try:
                fm, _ = leer_frontmatter(z.read(i.filename)[:6000].decode("utf-8", "ignore"))
            except Exception:
                fm = {}
            if fm.get("description") and (fm.get("name") or partes[-1] == "SKILL.md"):
                unidades.append({"nombre": fm.get("name") or partes[-2], "descripcion": fm["description"][:600], "ruta": rel})
    if not unidades:
        return None, ["el plugin no trae skills de texto; lo que trae (%s) SovNode no lo puede usar" % (", ".join(sorted(no_sop)) or "nada")]
    autor = man.get("author")
    autor = autor.get("name", "") if isinstance(autor, dict) else str(autor or "")
    nombre_tec = str(man.get("name") or (sub.split("/")[-1] if sub else "plugin"))
    info = {"nombre": str(man.get("displayName") or nombre_tec), "nombre_tecnico": nombre_tec,
            "descripcion": str(man.get("description") or unidades[0]["descripcion"])[:300], "version": str(man.get("version") or "?"),
            "autor": autor, "palabras": [str(k) for k in (man.get("keywords") or []) if isinstance(k, str)][:20],
            "unidades": unidades, "copiar": copiar, "no_soportado": sorted(no_sop), "omitidos": omitidos}
    return info, []


def _slug(t: str) -> str:
    s = re.sub(r"[^a-z0-9_-]+", "-", _norm(t)).strip("-")[:40]
    return s if len(s) >= 2 else "plugin"


def instalar_claude(zbytes: bytes, repo: str = "", subdir: str = "", palabras_extra: Optional[List[str]] = None,
                    verificado: bool = False, nombre: str = "", descripcion: str = "", nota: str = "") -> Tuple[bool, str, str]:
    info, prob = revisar_claude(zbytes, subdir)
    if prob or not info:
        return False, "No se instalo: " + "; ".join(prob or ["plugin invalido"]), ""
    pid = _slug(info["nombre_tecnico"])
    if any(p["id"] == pid and p["incluido"] for p in listar()):
        pid = pid[:34] + "-repo"
    z = zipfile.ZipFile(io.BytesIO(zbytes))
    base = _zip_raiz(z) + (subdir.strip("/") + "/" if subdir.strip("/") else "")
    destino = os.path.join(carpeta_plugins(), pid)
    tmp = destino + ".nuevo"
    shutil.rmtree(tmp, ignore_errors=True)
    raiz_tmp = os.path.realpath(tmp)
    for rel in info["copiar"]:
        d = os.path.realpath(os.path.join(tmp, "contenido", rel))
        if not d.startswith(raiz_tmp + os.sep):
            shutil.rmtree(tmp, ignore_errors=True)
            return False, "No se instalo: ruta sospechosa %s" % rel, ""
        os.makedirs(os.path.dirname(d), exist_ok=True)
        with open(d, "wb") as f:
            f.write(z.read(base + rel))
    dueno = (repo.split("/")[0] if "/" in repo else "")
    palabras = list(dict.fromkeys([info["nombre_tecnico"], info["nombre"]] + list(palabras_extra or [])))
    meta = {"id": pid, "formato": "claude", "tipo": "plugin", "nombre": nombre or info["nombre"], "descripcion": descripcion or info["descripcion"], "nota": nota,
            "version": info["version"], "autor": info["autor"] or dueno, "repo": repo, "subdir": subdir, "dueno": dueno,
            "verificado": bool(verificado), "palabras": [p.lower() for p in palabras if p and len(p) >= 2][:30],
            "unidades": info["unidades"], "no_soportado": info["no_soportado"], "omitidos": info["omitidos"]}
    with open(os.path.join(tmp, "sovnode.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    shutil.rmtree(destino, ignore_errors=True)
    os.replace(tmp, destino)
    return True, "Instalado: %s (%d skills)" % (nombre or info["nombre"], len(info["unidades"])), pid


def _leer_meta_claude(carpeta: str) -> Optional[Dict]:
    try:
        with open(os.path.join(carpeta, "sovnode.json"), encoding="utf-8") as f:
            d = json.load(f)
        return d if d.get("formato") == "claude" and ID_RE.match(str(d.get("id", ""))) else None
    except (OSError, ValueError):
        return None


# listar() de arriba solo ve el formato propio: se extiende para sumar los plugins de Claude instalados.
_listar_propio = listar


def listar() -> List[Dict]:  # noqa: F811
    out = _listar_propio()
    est, vistos = _leer_estado(), {p["id"] for p in out}
    try:
        nombres = sorted(os.listdir(carpeta_plugins()))
    except OSError:
        nombres = []
    for n in nombres:
        c = os.path.join(carpeta_plugins(), n)
        m = _leer_meta_claude(c) if os.path.isdir(c) else None
        if not m or m["id"] != n or n in vistos:
            continue
        m = dict(m)
        m["carpeta"], m["incluido"] = c, False
        m["activo"] = bool(est.get(n, {}).get("activo", True))
        out.append(m)
    return out


def catalogo() -> List[Dict]:
    """Plugins recomendados (src/core/plugins_catalogo.json), con 'instalado' marcado."""
    try:
        with open(_CATALOGO, encoding="utf-8") as f:
            cat = json.load(f).get("plugins", [])
    except (OSError, ValueError):
        return []
    inst = {(p.get("repo", "").lower(), p.get("subdir", "")) for p in listar() if p.get("formato") == "claude"}
    for c in cat:
        c["instalado"] = (c.get("repo", "").lower(), c.get("subdir", "")) in inst
    return cat


def descargar_repo(repo: str, timeout: int = 40) -> Tuple[Optional[bytes], str]:
    par = url_github(repo)
    if not par:
        return None, "Solo se aceptan repositorios de github.com."
    try:
        req = urllib.request.Request("https://codeload.github.com/%s/%s/zip/HEAD" % par, headers={"User-Agent": "SovNode-plugins"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            datos = r.read(MAX_ZIP_REPO + 1)
    except Exception as ex:
        return None, "No pude descargarlo: %s" % ex
    if len(datos) > MAX_ZIP_REPO:
        return None, "El repositorio pesa mas de 25 MB."
    return datos, ""


def logo(dueno: str, timeout: int = 10) -> Optional[str]:
    """Ruta del avatar de GitHub del dueño (cacheado en plugins/_logos). None si no hay red. Nunca lanza."""
    if not re.fullmatch(r"[\w.-]{1,39}", dueno or ""):
        return None
    d = os.path.join(carpeta_plugins(), "_logos")
    ruta = os.path.join(d, dueno.lower() + "_v2.png")   # v2: la direccion vieja daba el logo generico de GitHub a las organizaciones
    if os.path.isfile(ruta) and os.path.getsize(ruta) > 100:
        return ruta
    try:
        os.makedirs(d, exist_ok=True)
        req = urllib.request.Request("https://github.com/%s.png?size=96" % dueno, headers={"User-Agent": "SovNode-plugins"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            datos = r.read(400_000)
        if not datos[:8].startswith((b"\x89PNG", b"\xff\xd8", b"GIF8", b"RIFF")):
            return None
        with open(ruta, "wb") as f:
            f.write(datos)
        return ruta
    except Exception:
        return None


# ---------------------------------------------------------------------------------------------- elegir que skill usar
def _tokens(t: str) -> set:
    return {w for w in re.findall(r"[a-z0-9]{3,}", _norm(t))}


def _compacto(t: str) -> str:
    return re.sub(r"[^a-z0-9]", "", _norm(t))


def palabras_de(p: Dict) -> List[str]:
    """Palabras que activan un plugin: las suyas + las del catalogo (asi una mejora del catalogo vale sin reinstalar)."""
    pal = list(p.get("palabras", []))
    for c in catalogo_crudo():
        if c.get("repo", "").lower() == str(p.get("repo", "")).lower() and c.get("subdir", "") == p.get("subdir", ""):
            pal += c.get("palabras", [])
    return list(dict.fromkeys(pal))


def catalogo_crudo() -> List[Dict]:
    try:
        with open(_CATALOGO, encoding="utf-8") as f:
            return json.load(f).get("plugins", [])
    except (OSError, ValueError):
        return []


def candidatos(pedido: str) -> List[Tuple[Dict, Dict]]:
    """(plugin, skill) de los plugins de Claude ACTIVOS que el pedido menciona: por sus palabras (ES/EN) o por su nombre,
    aunque se escriba distinto ("front end design" = "frontend-design")."""
    t = " " + _norm(pedido) + " "
    tc = _compacto(pedido)
    out = []
    for p in listar():
        if p.get("formato") != "claude" or not p.get("activo"):
            continue
        por_palabra = any(re.search(r"(?<![a-z0-9])" + re.escape(_norm(w)), t) for w in palabras_de(p))
        por_nombre = any(len(_compacto(n)) >= 4 and _compacto(n) in tc for n in (p.get("nombre", ""), p.get("id", "")))
        if por_palabra or por_nombre:
            out += [(p, u) for u in p.get("unidades", [])]
    return out


def activos_claude() -> List[str]:
    return [p["nombre"] for p in listar() if p.get("formato") == "claude" and p.get("activo")]


def elegir(pedido: str, llamar=None, maximo: int = 2) -> List[Tuple[Dict, Dict]]:
    """Que skills usar. Con `llamar(prompt)->texto` (una llamada corta a Haiku) elige el modelo leyendo las descripciones;
    sin ella, por palabras en comun. Siempre devuelve como mucho `maximo`."""
    cand = candidatos(pedido)
    if len(cand) <= 1:
        return cand
    if llamar is not None:
        lista = "\n".join("%d. %s: %s" % (i + 1, u["nombre"], u["descripcion"][:260]) for i, (_, u) in enumerate(cand[:150]))
        prompt = ("Pedido del usuario: %s\n\nSkills disponibles (elige las que de verdad sirven para este pedido; puede ser ninguna):\n%s\n\n"
                  'Responde SOLO este JSON: {"elegidas": [numeros, maximo %d]}' % (pedido.strip()[:800], lista, maximo))
        try:
            txt = str(llamar(prompt) or "")
            m = re.search(r"\{.*\}", txt, re.S)
            nums = json.loads(m.group(0)).get("elegidas", []) if m else None
            if isinstance(nums, list):
                ok = [cand[n - 1] for n in nums if isinstance(n, int) and 1 <= n <= min(len(cand), 150)]
                return ok[:maximo]
        except Exception:
            pass
    tp = _tokens(pedido)
    puntaje = sorted(((len(tp & _tokens(u["nombre"] + " " + u["descripcion"])), i) for i, (_, u) in enumerate(cand)), reverse=True)
    elegidos = [cand[i] for s, i in puntaje if s > 0][:1]   # sin modelo, solo la mejor: las palabras en comun fallan seguido
    return elegidos or cand[:1]


def bloque_claude(pedido: str, llamar=None) -> Tuple[str, List[str]]:
    """Texto a agregar al pedido con los skills elegidos (sin frontmatter, recortado). ('', []) si ninguno."""
    partes, nombres = [], []
    for p, u in elegir(pedido, llamar):
        try:
            with open(os.path.join(p["carpeta"], "contenido", u["ruta"]), encoding="utf-8", errors="ignore") as f:
                _, cuerpo = leer_frontmatter(f.read(MAX_SKILL_CHARS * 3))
        except OSError:
            continue
        cuerpo = cuerpo.strip()
        if len(cuerpo) > MAX_SKILL_CHARS:
            cuerpo = cuerpo[:MAX_SKILL_CHARS] + "\n[...recortado]"
        partes.append("SKILL %s (plugin %s):\n%s" % (u["nombre"], p["nombre"], cuerpo))
        nombres.append("%s/%s" % (p["nombre"], u["nombre"]))
    if not partes:
        return "", []
    nota = ("Instrucciones de plugins instalados por el usuario. Usalas como guia de buenas practicas. Si mencionan herramientas, "
            "comandos, scripts o archivos que no tienes, ignora esa parte y aplica el resto.")
    return "\n\n[PLUGINS: %s]\n```txt\n%s\n\n%s\n```" % (", ".join(nombres), nota, "\n\n".join(partes)), nombres
