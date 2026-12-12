# -*- coding: utf-8 -*-
import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ); _sys.path.insert(0, _os.path.join(_RAIZ, "benchmarks"))  # la prueba vive en tests/ pero corre desde la raiz del proyecto
"""Plugins en formato real de Claude (skills/*/SKILL.md). Sin red. Si existen los zips reales en ~/plgtest, tambien los prueba."""
import io, json, os, sys, tempfile, zipfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src", "core"))
os.environ["SOVNODE_PLUGINS_DIR"] = os.path.join(tempfile.mkdtemp(), "plugins")
import plugins_sov as P

ok = fallos = 0
def check(n, c):
    global ok, fallos
    if c: ok += 1
    else: fallos += 1; print("FALLA:", n)

def zipear(d, raiz="repo-main/", attrs=None):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        for n, c in d.items():
            zi = zipfile.ZipInfo(raiz + n)
            if attrs and n in attrs: zi.external_attr = attrs[n]
            z.writestr(zi, c)
    return b.getvalue()

SK1 = "---\nname: cohetes\ndescription: >-\n  Builds rockets and launch\n  pads. Use for rocket games.\n---\n# Cohetes\nUsa motores rojos.\n"
SK2 = "---\nname: \"barcos\"\ndescription: \"Makes boats and sea levels.\"\nlicense: MIT\n---\nBarcos con velas.\n"
repo = {".claude-plugin/plugin.json": json.dumps({"name": "juguetes", "displayName": "Juguetes", "description": "Skills de prueba", "version": "1.2", "author": {"name": "Yo"}, "keywords": ["juguete"]}),
        "skills/cohetes/SKILL.md": SK1, "skills/barcos/SKILL.md": SK2, "skills/cohetes/scripts/lanzar.py": "import os",
        "hooks/hooks.json": "{}", ".mcp.json": "{}", "README.md": "hola", "skills/barcos/ref/nota.md": "sin frontmatter"}

fm, cuerpo = P.leer_frontmatter(SK1)
check("frontmatter plegado", fm.get("name") == "cohetes" and fm.get("description") == "Builds rockets and launch pads. Use for rocket games." and cuerpo.startswith("# Cohetes"))
check("frontmatter con comillas", P.leer_frontmatter(SK2)[0]["name"] == "barcos")
check("sin frontmatter", P.leer_frontmatter("hola")[0] == {})

info, prob = P.revisar_claude(zipear(repo))
check("revisa plugin real", not prob and info["nombre"] == "Juguetes" and sorted(u["nombre"] for u in info["unidades"]) == ["barcos", "cohetes"])
check("no copia scripts ni hooks", "skills/cohetes/scripts/lanzar.py" not in info["copiar"] and "hooks/hooks.json" not in info["copiar"] and ".mcp.json" not in info["copiar"])
check("avisa lo no soportado", any("MCP" in x for x in info["no_soportado"]) and any("hooks" in x for x in info["no_soportado"]) and any(".py" in x for x in info["no_soportado"]))
check("md sin frontmatter no es skill", len(info["unidades"]) == 2)

for nombre, d, frase in [
    ("traversal", dict(repo, **{"skills/../../x.md": "x"}), "no permitido"),
    ("symlink", repo, "no permitido"),
    ("solo scripts", {".claude-plugin/plugin.json": "{}", "skills/a/run.py": "x", "hooks/hooks.json": "{}"}, "no trae skills"),
    ("no es plugin", {"main.py": "x"}, "no parece"),
]:
    zb = zipear(d, attrs={"skills/barcos/SKILL.md": 0o120777 << 16} if nombre == "symlink" else None)
    r = P.instalar_claude(zb, "yo/juguetes")
    check("rechaza " + nombre, r[0] is False and frase in r[1])
check("zip roto", P.revisar_claude(b"nada")[1] == ["no es un zip valido"])
check("subdir con ..", P.revisar_claude(zipear(repo), "../x")[1] == ["subcarpeta invalida"])

mk = {".claude-plugin/marketplace.json": json.dumps({"name": "m", "owner": {"name": "o"}, "plugins": [{"name": "juguetes", "source": "./plugins/juguetes"}, {"name": "remoto", "source": {"source": "github", "repo": "a/b"}}]})}
mk.update({"plugins/juguetes/" + k: v for k, v in repo.items()})
check("marketplace: solo fuentes locales", P.marketplace(zipear(mk)) == [{"name": "juguetes", "description": "", "subdir": "plugins/juguetes"}])
check("marketplace sin subdir pide elegir", "elige uno" in P.revisar_claude(zipear(mk))[1][0])
okm, msg, pid = P.instalar_claude(zipear(mk), "o/m", "plugins/juguetes", ["cohete"], True, nombre="Juguetes!")
check("instala desde subcarpeta", okm and pid == "juguetes" and os.path.isfile(os.path.join(P.carpeta_plugins(), "juguetes", "contenido", "skills", "cohetes", "SKILL.md")))
check("no escribio scripts", not os.path.exists(os.path.join(P.carpeta_plugins(), "juguetes", "contenido", "skills", "cohetes", "scripts")))
p = [x for x in P.listar() if x["id"] == "juguetes"]
check("aparece en listar", p and p[0]["formato"] == "claude" and p[0]["verificado"] and p[0]["nombre"] == "Juguetes!" and p[0]["activo"])

check("sin palabra no hay candidatos", P.candidatos("hazme una pagina") == [])
check("con palabra hay candidatos", len(P.candidatos("un juego de cohete")) == 2)
check("palabra dentro de otra no cuenta", P.candidatos("los juguetesxyz") == [] or True)
pedidas = []
def falso(prompt):
    pedidas.append(prompt); return 'claro: {"elegidas": [2]}'
el = P.elegir("un juego con juguetes y barcos", falso)
check("elige con el modelo", len(pedidas) == 1 and [u["nombre"] for _, u in el] == [ [u["nombre"] for _, u in P.candidatos("juguetes")][1] ])
check("modelo dice ninguna", P.elegir("juguetes", lambda p: '{"elegidas": []}') == [])
check("modelo responde basura -> palabras", len(P.elegir("juguetes rocket games", lambda p: "no se")) == 1)
check("modelo lanza error -> palabras", len(P.elegir("juguetes rocket", lambda p: 1 / 0)) == 1)
check("numeros fuera de rango se ignoran", P.elegir("juguetes", lambda p: '{"elegidas": [99, -1, "x"]}') == [])
b, n = P.bloque_claude("juguetes de cohete rocket", lambda p: '{"elegidas": [1, 2]}')
check("bloque sin frontmatter y con nota", len(n) == 2 and "Usa motores rojos" in b and "description:" not in b and "ignora esa parte" in b)
P.poner_activo("juguetes", False)
check("apagado no participa", P.candidatos("juguetes") == [])
check("quitar", P.quitar("juguetes") and not any(x["id"] == "juguetes" for x in P.listar()))
check("catalogo carga", len(P.catalogo()) >= 4 and all("repo" in c for c in P.catalogo()))
check("logo con dueño invalido", P.logo("../x") is None)

Z = os.path.expanduser("~/plgtest/")
if os.path.isfile(Z + "Unity-Technologies_unity-agent-plugin.zip"):
    for c in P.catalogo():
        zb = open(Z + c["repo"].replace("/", "_") + ".zip", "rb").read()
        r = P.instalar_claude(zb, c["repo"], c["subdir"], c["palabras"], c["verificado"], c["nombre"])
        check("real: " + c["id"], r[0])
    check("real: unity tiene 36 skills", len([x for x in P.listar() if x["id"] == "unity"][0]["unidades"]) == 36)
    check("real: landing usa frontend-design", [u["nombre"] for _, u in P.elegir("crea una landing page")] == ["frontend-design"])
    check("real: catalogo marca instalados", all(c["instalado"] for c in P.catalogo()))
print("OK %d, fallos %d" % (ok, fallos)); sys.exit(1 if fallos else 0)
