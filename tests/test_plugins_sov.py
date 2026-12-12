# -*- coding: utf-8 -*-
import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ); _sys.path.insert(0, _os.path.join(_RAIZ, "benchmarks"))  # la prueba vive en tests/ pero corre desde la raiz del proyecto
import io, json, os, sys, tempfile, zipfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src", "core"))
os.environ["SOVNODE_PLUGINS_DIR"] = os.path.join(tempfile.mkdtemp(), "plugins")
import plugins_sov as P

ok = fallos = 0
def check(n, c):
    global ok, fallos
    if c: ok += 1
    else: fallos += 1; print("FALLA:", n)

def zipear(archivos, extra_attr=None):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        for n, c in archivos.items():
            zi = zipfile.ZipInfo(n)
            if extra_attr and n in extra_attr: zi.external_attr = extra_attr[n]
            z.writestr(zi, c)
    return b.getvalue()

man = {"id": "demo-uno", "nombre": "Demo", "descripcion": "Prueba", "tipo": "skill", "palabras": ["cohete"], "instrucciones": "instrucciones.md", "archivos": ["instrucciones.md"]}
buen = {"plugin.json": json.dumps(man), "instrucciones.md": "Usa un cohete rojo.", "LICENSE": "MIT"}

# manifiesto
check("valido", P.validar_manifiesto(man) == [])
check("id malo", any("id" in e for e in P.validar_manifiesto(dict(man, id="../x"))))
check("tipo malo", any("tipo" in e for e in P.validar_manifiesto(dict(man, tipo="codigo"))))
check("ruta con ..", any("archivos" in e for e in P.validar_manifiesto(dict(man, archivos=["../a.md"]))))
check("skill sin instrucciones", any("instrucciones" in e for e in P.validar_manifiesto({k: v for k, v in man.items() if k != "instrucciones"})))

# incluidos
ids = {p["id"] for p in P.listar()}
check("incluidos listados", {"plataformas", "sprites", "estilos-paginas", "piezas-3d"} <= ids)
check("skill de ejemplo apagado por defecto", P.activo("piezas-3d") is False and P.activo("plataformas") is True)
check("inexistente usa defecto", P.activo("nada", True) is True and P.activo("nada", False) is False)
check("encender/apagar", P.poner_activo("plataformas", False) and P.activo("plataformas") is False and P.poner_activo("plataformas", True))
check("poner_activo de id inexistente", P.poner_activo("nada", True) is False)

# revisar / instalar
m, arch, prob = P.revisar(zipear(buen))
check("revisa bien (LICENSE se ignora)", m and prob == [] and sorted(arch) == ["instrucciones.md", "plugin.json"])
m2, a2, p2 = P.revisar(zipear({"repo-main/" + k: v for k, v in buen.items()}))
check("acepta una carpeta superior", p2 == [] and m2["id"] == "demo-uno")
ok1, msg, pid = P.instalar(zipear(buen))
check("instala", ok1 and pid == "demo-uno" and os.path.isfile(os.path.join(P.carpeta_plugins(), "demo-uno", "instrucciones.md")))
check("aparece en la lista, activo", any(p["id"] == "demo-uno" and p["activo"] and not p["incluido"] for p in P.listar()))
txt, nombres = P.bloque_para("hazme un COHETE en 3d")
check("inyecta instrucciones al pedido", nombres == ["Demo"] and "cohete rojo" in txt and txt.startswith("\n\n[PLUGINS ACTIVOS"))
check("no inyecta si no aplica", P.bloque_para("hazme una pagina") == ("", []))
P.poner_activo("demo-uno", False)
check("apagado no inyecta", P.bloque_para("un cohete") == ("", []))
P.poner_activo("demo-uno", True)
check("ignora tildes y mayusculas", P.bloque_para("COHETÉ")[1] == ["Demo"] and P.bloque_para("Un Cohete")[1] == ["Demo"])
ok2, msg2, _ = P.instalar(zipear(dict(buen, **{"instrucciones.md": "version 2"})))
check("reinstalar actualiza", ok2 and open(os.path.join(P.carpeta_plugins(), "demo-uno", "instrucciones.md")).read() == "version 2")

# ataques
for nombre, z, frase in [
    ("codigo python", zipear(dict(buen, **{"hook.py": "import os"})), "no permitido"),
    ("ejecutable", zipear(dict(buen, **{"x.exe": "MZ"})), "no permitido"),
    ("bat", zipear(dict(buen, **{"x.bat": "del /s"})), "no permitido"),
    ("path traversal", zipear(dict(buen, **{"../../evil.md": "x"})), ""),
    ("ruta absoluta", zipear(dict(buen, **{"/etc/x.md": "x"})), ""),
    ("symlink", zipear(dict(buen, **{"l.md": "/etc/passwd"}), {"l.md": 0o120777 << 16}), "enlace"),
    ("sin plugin.json", zipear({"a.md": "x"}), "plugin.json"),
    ("zip roto", b"no es zip", "zip"),
    ("gestionado_por no permitido", zipear(dict(buen, **{"plugin.json": json.dumps(dict(man, gestionado_por="orquestador"))})), "gestionado_por"),
    ("id de incluido", zipear(dict(buen, **{"plugin.json": json.dumps(dict(man, id="sprites"))})), "incluido"),
]:
    r = P.instalar(z)
    check("rechaza: " + nombre, r[0] is False and frase in r[1])
check("ataques no dejaron rastro", sorted(os.listdir(P.carpeta_plugins())) == ["demo-uno", "estado.json"])
check("no escribio fuera", not os.path.exists(os.path.join(P.carpeta_plugins(), "..", "..", "evil.md")))

# bomba de descompresion
grande = zipear({"plugin.json": json.dumps(man), "instrucciones.md": "a" * (16 * 1024 * 1024)})
check("rechaza zip enorme descomprimido", P.revisar(grande)[2] != [])
# quitar
check("no quita incluidos", P.quitar("sprites") is False)
check("quita instalado", P.quitar("demo-uno") and not os.path.exists(os.path.join(P.carpeta_plugins(), "demo-uno")))
check("quitar id invalido", P.quitar("../x") is False)

# github url
check("url valida", P.url_github("https://github.com/u/r") == ("u", "r") and P.url_github("u/r.git") == ("u", "r") and P.url_github("https://github.com/u/r/tree/main") == ("u", "r"))
for mal in ("http://github.com/u/r", "https://evil.com/u/r", "https://github.com.evil.com/u/r", "file:///etc", "", "https://github.com/u"):
    check("url rechazada: " + mal, P.url_github(mal) is None)
d, motivo = P.descargar_github("https://evil.com/u/r")
check("descarga rechaza hosts raros sin red", d is None and "github.com" in motivo)
print("OK %d, fallos %d" % (ok, fallos)); sys.exit(1 if fallos else 0)
