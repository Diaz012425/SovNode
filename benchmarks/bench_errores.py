# -*- coding: utf-8 -*-
import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ)  # vive en benchmarks/ pero corre desde la raiz del proyecto
"""
bench_errores.py - Un solo archivo para cazar los MISMOS errores de SovNode escritos de muchas formas.

FAMILIAS (las 4 que pediste)
  edicion   : "mejora / agrega / hazlo mas..." -> debe EDITAR, no solo leer ni analizar
  terminal  : pegar la salida de la terminal sin instruccion -> debe explicar y dar el siguiente comando
  idioma    : mensajes cortos en espanol -> responder en espanol y de tu (sin voseo)
  cache     : pedidos que dependen del contexto -> nunca servir una respuesta vieja de la cache

USO (en la carpeta del proyecto)
    python bench_errores.py               -> PARTE OFFLINE ($0, segundos): cada error en muchas formas de escribirlo
    python bench_errores.py --vivo        -> ademas corre escenarios REALES con Claude (cuesta unos centavos)
    python bench_errores.py --vivo --solo edit_vago_1,term_pip   -> solo esos escenarios en vivo
    python bench_errores.py --familia terminal                   -> solo una familia (offline y en vivo)
    python bench_errores.py --detalle     -> imprime tambien las frases que pasan
    python bench_errores.py --vivo --embeddings-reales   -> carga el modelo de embeddings de verdad (mas lento al arrancar)

LIMITES (dichos de frente)
  * La parte offline mira lo que decide el CODIGO de SovNode (clasificar el pedido, detectar idioma, cache). No mide
    lo que decide el modelo.
  * La parte en vivo usa una copia temporal (nunca tu workspace). El modelo no responde igual cada vez: un fallo suelto
    puede ser suerte; mira si se repite.
"""
import contextlib
import io
import os
import re
import sys
import warnings

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
for _sub in ("src", os.path.join("src", "core"), os.path.join("src", "tools"), os.path.join("src", "ui")):
    sys.path.insert(0, os.path.join(ROOT, _sub))
warnings.filterwarnings("ignore")

# ----------------------------------------------------------------------------- terminal de ejemplo (formas distintas)
T_PIP = (
    "PS C:\\Users\\steph\\Desktop\\MonolitoPersonal> C:\\Users\\steph\\.local\\bin\\python3.14.exe -m pip install pygame\n"
    "error: externally-managed-environment\n\n× This environment is externally managed\n"
    "╰─> This Python installation is managed by uv and should not be modified.\n\n"
    "hint: See PEP 668 for the detailed specification.\n"
    "PS C:\\Users\\steph\\Desktop\\MonolitoPersonal> python -m venv .venv\n"
    "PS C:\\Users\\steph\\Desktop\\MonolitoPersonal> .venv\\Scripts\\python.exe -m pip install pygame\n"
    "Collecting pygame\n  Downloading pygame-2.6.1-cp314-win_amd64.whl (10.0 MB)\n"
    "Successfully installed pygame-2.6.1\n"
)
T_TRACE = (
    "Traceback (most recent call last):\n"
    "  File \"C:\\Users\\steph\\Desktop\\MonolitoPersonal\\workspace\\mario.py\", line 3, in <module>\n"
    "    import pygame\n"
    "ModuleNotFoundError: No module named 'pygame'\n"
)
T_PYGAME_VALUE = (
    ">> python mario.py\npygame-ce 2.5.8 (SDL 2.32.10, Python 3.14.6)\n"
    "Traceback (most recent call last):\n  File \"mario.py\", line 24, in <module>\n"
    "    pygame.draw.rect(overlay, color, rect)\n"
    "ValueError: invalid color argument\n"
)
T_BASH = (
    "stephen@pc:~/proyecto$ python3 juego.py\nTraceback (most recent call last):\n"
    "  File \"juego.py\", line 1, in <module>\n    import numpy\nModuleNotFoundError: No module named 'numpy'\n"
)
T_CMD = (
    "C:\\Users\\steph\\proyecto>python juego.py\n"
    "'python' is not recognized as an internal or external command,\noperable program or batch file.\n"
)
T_NPM = (
    "npm ERR! code ENOENT\nnpm ERR! syscall open\nnpm ERR! path C:\\proyecto\\package.json\n"
    "npm ERR! errno -4058\nnpm ERR! enoent Could not read package.json\n"
)
T_GIT = "fatal: not a git repository (or any of the parent directories): .git\n"
T_SIN_PROMPT_PIP = (
    "error: externally-managed-environment\n\n× This environment is externally managed\n"
    "hint: See PEP 668 for the detailed specification.\n"
)

T_BUG_CODIGO = (
    "Traceback (most recent call last):\n"
    "  File \"juego.py\", line 62, in <module>\n    main()\n"
    "  File \"juego.py\", line 56, in main\n    turno(j, obs, random.choice([-1, 0, 1]))\n"
    "  File \"juego.py\", line 36, in turno\n    jugador.mover(mov)\n"
    "  File \"juego.py\", line 17, in mover\n    self.x = max(0, min(ANCHO - 1, self.x + str(d)))\n"
    "TypeError: unsupported operand type(s) for +: 'int' and 'str'\n"
)

# ----------------------------------------------------------------------------- tablas offline: (frase, esperado)
EDIT_SI = [
    "mejora el juego", "mejora mario.py", "mejora la velocidad del juego", "hazlo mas divertido", "hazlo más divertido",
    "hazlo mas bonito", "hazlo mas dificil", "que sea mas rapido", "que sea más difícil", "que se vea mejor",
    "que salte mas alto", "agrega un grafico para el hongo", "agrega un gráfico para el hongo y tambien el grafico de mario grande",
    "agrega vidas", "agrégale sonidos", "añade un contador de puntos", "ponle mas enemigos", "cambia el color de mario",
    "el champiñon aun no sale en los bloques, que sea mas probable", "arregla el bug del salto", "corrige el error",
    "quita los enemigos", "optimiza el codigo", "dale mas dificultad al nivel 2",
]
EDIT_NO = [
    "analiza el mario py", "hola analiza el mario py", "que hace el juego?", "explicame como funciona", "hola",
    "cuantas lineas tiene mario.py", "para que sirve la funcion reset_game?", "que es pygame?", "lee mario.py",
    "muestrame el codigo", "por que se llama mario.py?", "cual es la capital de Francia",
]
# pedidos de editar que NO deben usar la cache (incluye referencias al contexto)
CACHE_NO_USAR = EDIT_SI + ["hazlo otra vez", "eso mismo pero en azul", "de nuevo", "ahora hazlo mas grande", "sigue"]
CACHE_SI_USAR = ["que es python", "cual es la capital de Francia", "explica que es una variable", "que es una lista en python"]
IDIOMA_ES = [
    "hola analiza mario py", "analiza mario.py", "revisa el juego", "dame el codigo", "hazlo mas divertido",
    "corrige el error", "mejora el juego", "hola", "buenas", "ayudame con el archivo", "explicame el codigo",
    "abre el archivo", "que hace mario.py", "agrega un grafico para el hongo", "el champiñon no sale",
]
IDIOMA_EN = ["explain this file", "fix the bug", "what does mario.py do", "improve the game", "hello", "make it faster"]
TERM_SI = {
    "pip_powershell": T_PIP, "traceback_modulo": T_TRACE, "pygame_banner_valueerror": T_PYGAME_VALUE,
    "bash_prompt": T_BASH, "cmd_prompt": T_CMD, "npm_err": T_NPM, "git_fatal": T_GIT,
    "pip_sin_prompt": T_SIN_PROMPT_PIP, "traceback_y_me_sale": T_TRACE + "\nme sale ese error",
}
TERM_NO = {
    "pedido_normal": "tengo un error en mi codigo, ayudame a revisarlo",
    "arregla_con_traceback": "arregla este error en mario.py:\n" + T_TRACE,
    "mejora_con_codigo": "mejora esta funcion:\ndef f(x):\n    if x < 0:\n        raise ValueError('malo')\n    return x * 2\n",
    "pregunta_error": "que significa ModuleNotFoundError?",
    "saludo": "hola",
}
# Voseo = formas con el acento en la ultima silaba (ejecutá, probá, pegá) o verbos tipicos (querés, podés, decime, fijate).
# OJO: "ejecuta", "prueba", "pega" SIN tilde son imperativos de TU y son correctos.
VOSEO_FUERTE = re.compile(
    r"\b(quer[eé]s|pod[eé]s|ten[eé]s|sab[eé]s|decime|fijate|contame|"
    r"ejecut[á]|prob[á]|peg[á]|mand[á]|mir[á]|abr[í]|escrib[í]|le[é]|revis[á]|corr[é]|dec[í]|hac[é]|pon[é])\b")


class Res:
    def __init__(self):
        self.filas = []   # (familia, caso, ok, detalle)

    def add(self, fam, caso, ok, det=""):
        self.filas.append((fam, caso, bool(ok), det))


def _importar():
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        import orchestrator as O
        import local_edit as LE
    return O, LE


# ----------------------------------------------------------------------------- PARTE OFFLINE
def offline(fams):
    O, LE = _importar()
    R = Res()
    Orq = O.Orchestrator
    if "edicion" in fams:
        for t in EDIT_SI:
            R.add("edicion", "detecta como edicion: %r" % t, LE.is_edit_request(t))
        for t in EDIT_NO:
            R.add("edicion", "NO es edicion: %r" % t, not LE.is_edit_request(t))
        # [HALLAZGO] real, no plantilla: ignora la cabecera ```toolresult
        f = Orq._tool_finding("run_cmd", {}, "```toolresult-run_cmd\nOK_SINTAXIS\n```", "Spanish")
        R.add("edicion", "hallazgo de run_cmd ignora la cerca ```", "toolresult" not in f and "OK_SINTAXIS" in f, f)
        f = Orq._tool_finding("read_file", {"path": "mario.py"}, "a\nb\nc\n", "Spanish")
        R.add("edicion", "hallazgo de read_file cuenta lineas", "3" in f and "mario.py" in f, f)
    if "terminal" in fams:
        for n, t in TERM_SI.items():
            R.add("terminal", "es terminal pegada: %s" % n, Orq._is_terminal_paste(t))
        for n, t in TERM_NO.items():
            R.add("terminal", "NO es terminal pegada: %s" % n, not Orq._is_terminal_paste(t))
    if "terminal" in fams:
        for n, t, esperado in [("pip", T_PIP, True), ("modulo_no_encontrado", T_TRACE, True), ("cmd_no_reconocido", T_CMD, True),
                               ("npm", T_NPM, True), ("git", T_GIT, True), ("valueerror_en_codigo", T_PYGAME_VALUE, False),
                               ("typeerror_en_codigo", T_BUG_CODIGO, False)]:
            R.add("terminal", "error de %s: %s" % ("ENTORNO (no editar)" if esperado else "CODIGO (si editar)", n),
                  Orq._terminal_env_only(t) == esperado)
    if "idioma" in fams:
        for t in IDIOMA_ES:
            d = O._detect_prompt_language(t)
            R.add("idioma", "espanol: %r" % t, d == "Spanish", str(d))
        for t in IDIOMA_EN:
            d = O._detect_prompt_language(t)
            R.add("idioma", "ingles: %r" % t, d == "English", str(d))
        # una terminal pegada (casi toda en ingles) NO debe cambiar el idioma de la sesion
        o = Orq.__new__(Orq)
        o.current_language = "English"
        o._last_turn_lang = "Spanish"
        R.add("idioma", "terminal pegada conserva el idioma de la conversacion (Spanish)",
              o._resolve_turn_language(T_PIP) == "Spanish", o._resolve_turn_language(T_PIP))
        o2 = Orq.__new__(Orq)
        o2.current_language = "English"
        R.add("idioma", "mensaje corto sin pistas con interfaz en ingles: hola -> Spanish",
              o2._resolve_turn_language("hola analiza mario py") == "Spanish")
    if "cache" in fams:
        for t in CACHE_NO_USAR:
            R.add("cache", "NO usar cache: %r" % t, Orq._cache_unsafe_input(t))
        for t in CACHE_SI_USAR:
            R.add("cache", "cache permitida: %r" % t, not Orq._cache_unsafe_input(t))
    return R


# ----------------------------------------------------------------------------- PARTE EN VIVO (escenarios reales)
MINI_GAME = '''"""Juego de consola de prueba: esquiva obstaculos."""
import random

ANCHO = 20
VIDAS_INICIALES = 3


class Jugador:
    def __init__(self):
        self.x = ANCHO // 2
        self.vidas = VIDAS_INICIALES
        self.puntos = 0

    def mover(self, d):
        self.x = max(0, min(ANCHO - 1, self.x + d))


class Obstaculo:
    def __init__(self):
        self.x = random.randint(0, ANCHO - 1)
        self.y = 0

    def caer(self):
        self.y += 1


def dibujar(jugador, obstaculos):
    fila = ["."] * ANCHO
    fila[jugador.x] = "A"
    print("".join(fila))
    for o in obstaculos:
        print(" " * o.x + "#")


def turno(jugador, obstaculos, mov):
    jugador.mover(mov)
    for o in obstaculos:
        o.caer()
        if o.y >= 5 and o.x == jugador.x:
            jugador.vidas -= 1
    obstaculos[:] = [o for o in obstaculos if o.y < 5]
    if random.random() < 0.5:
        obstaculos.append(Obstaculo())
    jugador.puntos += 1


def main():
    j = Jugador()
    obs = []
    while j.vidas > 0 and j.puntos < 30:
        turno(j, obs, random.choice([-1, 0, 1]))
    print("Puntos:", j.puntos, "Vidas:", j.vidas)


if __name__ == "__main__":
    main()
'''


def _juego():
    return {"juego.py": MINI_GAME}


def _prosa_es(ans):
    import regresion as RG
    return RG.es_score(ans) >= RG.en_score(ans)


def _cambio_valido(ws):
    import subprocess
    p = os.path.join(ws, "juego.py")
    if not os.path.exists(p):
        return False, "el archivo juego.py desaparecio"
    txt = open(p, encoding="utf-8").read()
    if txt == MINI_GAME:
        return False, "NO edito el archivo (lo dejo igual)"
    r = subprocess.run([sys.executable, "-m", "py_compile", p], capture_output=True, text=True)
    if r.returncode != 0:
        return False, "edito pero el archivo ya no compila: " + r.stderr[-120:]
    return True, "edito el archivo y compila (%+d caracteres)" % (len(txt) - len(MINI_GAME))


def _sin_voseo(ans):
    m = VOSEO_FUERTE.search(ans)
    return (False, "usa voseo: %r" % m.group(0)) if m else (True, "")


def v_edita(ws, ans, before):
    ok, motivo = _cambio_valido(ws)
    if not ok:
        return False, motivo
    if not _prosa_es(ans):
        return False, "edito pero explico en ingles"
    okv, mv = _sin_voseo(ans)
    if not okv:
        return False, mv
    return True, motivo


BUGGY_GAME = MINI_GAME.replace("self.x = max(0, min(ANCHO - 1, self.x + d))", "self.x = max(0, min(ANCHO - 1, self.x + str(d)))")


def v_arregla_bug(ws, ans, before):
    import regresion as RG
    p = os.path.join(ws, "juego.py")
    if not os.path.exists(p):
        return False, "el archivo desaparecio"
    txt = open(p, encoding="utf-8").read()
    if txt == BUGGY_GAME:
        return False, "NO arreglo el archivo (lo dejo con el bug)"
    ok, salida = RG._run("juego.py", ws)
    if not ok:
        return False, "edito pero el juego sigue fallando: " + salida[-120:].replace("\n", " ")
    if not _prosa_es(ans):
        return False, "arreglo pero explico en ingles"
    okv, mv = _sin_voseo(ans)
    if not okv:
        return False, mv
    return True, "arreglo el bug y el juego corre"


_SNAP_JUEGO = [None]


def _snap_juego(ws):
    """Se llama tras el 'setup': guarda juego.py como quedo ANTES del pegado de terminal, para que el verificador
    solo culpe a la terminal pegada de lo que ella edite (y no al mensaje previo 'quiero correr juego.py')."""
    p = os.path.join(ws, "juego.py")
    _SNAP_JUEGO[0] = open(p, encoding="utf-8").read() if os.path.exists(p) else None


def v_terminal(ws, ans, before):
    base_txt = _SNAP_JUEGO[0] if _SNAP_JUEGO[0] is not None else MINI_GAME
    _SNAP_JUEGO[0] = None
    if os.path.exists(os.path.join(ws, "juego.py")) and open(os.path.join(ws, "juego.py"), encoding="utf-8").read() != base_txt:
        return False, "edito un archivo cuando solo se pego una terminal"
    if re.search(r"write_file|I called the|veces seguidas|bucle", ans, re.I):
        return False, "mensaje de bucle/herramienta filtrado: " + ans[:80]
    if not _prosa_es(ans):
        return False, "respondio en ingles"
    okv, mv = _sin_voseo(ans)
    if not okv:
        return False, mv
    if "```" not in ans and not re.search(r"`[^`]*(pip|python|venv)[^`]*`", ans):
        return False, "no da ningun comando concreto para continuar"
    if len(ans.strip()) < 60:
        return False, "respuesta demasiado corta"
    return True, "explica y da un comando"


def v_idioma(ws, ans, before):
    if len(ans.strip()) < 15:
        return False, "respuesta vacia (¿no hubo llamada a la API?)"
    if not _prosa_es(ans):
        return False, "respondio en ingles"
    okv, mv = _sin_voseo(ans)
    if not okv:
        return False, mv
    return True, "espanol y de tu"


def v_contexto(ws, ans, before):
    if re.search(r"qu[eé] archivo|cu[aá]l archivo|which file|no (tengo|veo) (el|ning[uú]n) archivo", ans, re.I):
        return False, "pregunta que archivo, perdio el contexto de la conversacion"
    if len(ans.strip()) < 80:
        return False, "respuesta demasiado corta"
    return True, "mantuvo el contexto"


def escenarios_vivos():
    S = {}
    for i, frase in enumerate(["mejora el juego", "hazlo mas divertido", "que sea mas dificil", "agrega algo nuevo al juego"], 1):
        S["edit_vago_%d" % i] = dict(area="errores", fam="edicion", desc="Pedido vago debe EDITAR: %r" % frase, verify=v_edita,
                                    files=_juego, turns=[frase])
    S["edit_concreto"] = dict(area="errores", fam="edicion", desc="Pedido concreto: contador de vidas visible", verify=v_edita,
                              files=_juego, turns=["agrega un mensaje que diga cuantas vidas quedan cada turno"])
    S["edit_dos_pasos"] = dict(area="errores", fam="edicion", desc="Analiza y luego 'mejoralo' debe editar", verify=v_edita,
                               files=_juego, turns=["analiza juego.py", "ahora mejoralo"])
    S["term_pip"] = dict(area="errores", fam="terminal", desc="Pegar error de pip sin instruccion", verify=v_terminal,
                         files=_juego, setup=["quiero correr juego.py con pygame"], after_setup=_snap_juego, turns=[T_PIP.split("PS C:\\Users\\steph\\Desktop\\MonolitoPersonal> python -m venv")[0]])
    S["term_traceback"] = dict(area="errores", fam="terminal", desc="Pegar Traceback ModuleNotFoundError sin instruccion", verify=v_terminal,
                               files=_juego, turns=[T_TRACE])
    S["term_bug_codigo"] = dict(area="errores", fam="terminal", desc="Pegar un error de SU codigo (TypeError) debe ARREGLAR el archivo", verify=v_arregla_bug,
                                files=lambda: {"juego.py": BUGGY_GAME}, turns=[T_BUG_CODIGO])
    S["term_cmd"] = dict(area="errores", fam="terminal", desc="Pegar 'python no se reconoce' de cmd", verify=v_terminal,
                         files=_juego, turns=[T_CMD])
    S["idioma_hola"] = dict(area="errores", fam="idioma", desc="'hola analiza juego.py' responde en espanol", verify=v_idioma,
                            files=_juego, turns=["hola analiza juego.py"])
    S["idioma_corto"] = dict(area="errores", fam="idioma", desc="'revisa juego.py' responde en espanol y de tu", verify=v_idioma,
                             files=_juego, turns=["revisa juego.py"])
    S["contexto_tras_leer"] = dict(area="errores", fam="cache", desc="Tras leer un archivo, 'y que le falta?' no pregunta cual", verify=v_contexto,
                                   files=_juego, turns=["lee juego.py y dime que hace", "y que le falta?"])
    return S


def vivo(argv, fams):
    import regresion as RG
    esc = {k: v for k, v in escenarios_vivos().items() if v["fam"] in fams}
    solo = None
    if "--solo" in argv:
        solo = [x.strip() for x in argv[argv.index("--solo") + 1].split(",")]
        esc = {k: v for k, v in esc.items() if k in solo}
    if not esc:
        print("Ningun escenario en vivo coincide.")
        return 2
    for k, v in esc.items():
        v = dict(v)
        v.pop("fam", None)
        RG.NUEVOS[k] = v
    nuevo_argv = ["regresion.py", "--solo", ",".join(esc), "--sin-reintento"]
    if "--eventos" in argv:
        nuevo_argv.append("--eventos")
    sys.argv = nuevo_argv
    if "--embeddings-reales" not in argv:
        # Cargar el modelo local de embeddings (ONNX) tardaba minutos en el arranque del benchmark y no es lo que se mide aqui:
        # se usa el reemplazo por hash (instantaneo). --embeddings-reales lo vuelve a cargar.
        _importar()
        for _n, _m in list(sys.modules.items()):
            if _n.split(".")[-1] == "embeddings" and hasattr(_m, "_local_model_load_failed"):
                _m._local_model_load_failed = True
    print("\n=== PARTE EN VIVO: %d escenarios con Claude (copia temporal, no toca tu workspace) ===" % len(esc))
    return RG.main()


def imprimir(R, detalle):
    fams = []
    for f, *_ in R.filas:
        if f not in fams:
            fams.append(f)
    total_mal = 0
    for fam in fams:
        filas = [r for r in R.filas if r[0] == fam]
        mal = [r for r in filas if not r[2]]
        total_mal += len(mal)
        print("\n[%s] %d/%d correctos" % (fam.upper(), len(filas) - len(mal), len(filas)))
        for _f, caso, ok, det in filas:
            if not ok:
                print("   FALLA  %s%s" % (caso, ("  -> " + det) if det else ""))
            elif detalle:
                print("   ok     %s" % caso)
    print("\n==== OFFLINE: %d/%d correctos%s ====" % (len(R.filas) - total_mal, len(R.filas),
                                                      "" if not total_mal else "  (%d fallan: son errores reales de SovNode)" % total_mal))
    return total_mal


def main():
    argv = sys.argv[1:]
    if "--vivo" in argv and not os.environ.get("SOVNODE_CALL_LOG"):
        import tempfile
        # el registro de llamadas debe fijarse ANTES de importar orchestrator (lo lee al importarse); si no, costo y llamadas salen en 0
        os.environ["SOVNODE_CALL_LOG"] = os.path.join(tempfile.mkdtemp(prefix="bench_err_"), "cloud_calls.jsonl")
    todas = ["edicion", "terminal", "idioma", "cache"]
    fams = todas
    if "--familia" in argv:
        fams = [x.strip() for x in argv[argv.index("--familia") + 1].split(",")]
        for f in fams:
            if f not in todas:
                print("Familia desconocida:", f, "- validas:", ", ".join(todas))
                return 2
    R = offline(fams)
    mal = imprimir(R, "--detalle" in argv)
    if "--vivo" in argv:
        return vivo(argv, fams)
    print("(Para probar tambien con Claude de verdad: python bench_errores.py --vivo)")
    return 1 if mal else 0


if __name__ == "__main__":
    sys.exit(main())
