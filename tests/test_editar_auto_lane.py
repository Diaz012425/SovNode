import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ); _sys.path.insert(0, _os.path.join(_RAIZ, "benchmarks"))  # la prueba vive en tests/ pero corre desde la raiz del proyecto
# prueba SIN gastar: orquestador falso + modelo falso de bench_mapa
import os, sys, json, shutil, tempfile, difflib
_A = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [_A, os.path.join(_A, "src", "core")]
import editar_auto_lane as EA, bench_mapa as B, mapa_proyecto as MP

class Falso:
    _lexical_guard = type("G", (), {"_passthrough": False})()
    _no_tools_once = False
    _claude_extra_tool_calls = []
    def _call_llm_raw(self, prompt, target_model=None, lang_override=None, system_override=None, num_predict_override=None, log_cb=None, perf_label="", **k):
        t, u = B.llamar_falso(system_override, [{"role": "user", "content": prompt}], num_predict_override)
        return t, 0, "stop"
    @staticmethod
    def _lane_build_edits(old, new):
        a = old.splitlines(True); b = new.splitlines(True)
        sm = difflib.SequenceMatcher(None, a, b, autojunk=False); edits = []; prev_end = 0
        for grp in sm.get_grouped_opcodes(2):
            i1, i2, j1, j2 = grp[0][1], grp[-1][2], grp[0][3], grp[-1][4]
            i1 = max(i1, prev_end); j1 = j1 + (i1 - grp[0][1])
            old_s, new_s = "".join(a[i1:i2]), "".join(b[j1:j2]); tries = 0
            while old.count(old_s) != 1 and tries < 25:
                if i1 - 1 >= prev_end and j1 - 1 >= 0 and a[i1 - 1] == b[j1 - 1]: i1 -= 1; j1 -= 1
                elif i2 < len(a) and j2 < len(b) and a[i2] == b[j2]: i2 += 1; j2 += 1
                else: break
                old_s, new_s = "".join(a[i1:i2]), "".join(b[j1:j2]); tries += 1
            if old.count(old_s) != 1 or not old_s: return [{"old_str": old, "new_str": new}]
            edits.append({"old_str": old_s, "new_str": new_s}); prev_end = i2
        return edits or [{"old_str": old, "new_str": new}]

PED = B.PEDIDOS["T1"][1]
def caso(nombre, proy, env, pedido=PED):
    os.environ["SOVNODE_EDITAR_AUTO"] = env
    tmp = tempfile.mkdtemp(); root = os.path.join(tmp, proy); shutil.copytree(os.path.join(B.PROY, proy), root, ignore=shutil.ignore_patterns("__pycache__"))
    antes = {r: open(os.path.join(root, r), encoding="utf-8").read() for r in MP.listar(root)}
    o = Falso(); logs = []
    r = EA.ejecutar(o, pedido, "Spanish", "claude-haiku-5-5", logs.append, 7, root)
    despues = {r_: open(os.path.join(root, r_), encoding="utf-8").read() for r_ in MP.listar(root)}
    intacto = antes == despues
    print("%-34s -> %s | original intacto: %s | extras: %d | backups: %s" % (nombre, ("DEVUELVE llamada " + json.loads(r.split('```json\n')[1].split('\n```')[0])["tool"]) if r else "None (camino normal)", intacto, len(o._claude_extra_tool_calls), os.path.isdir(os.path.join(root, ".sovnode_backups"))))
    for l in logs: print("     ", l[:150])
    return r, o, root
caso("apagado (env=0)", "biblioteca", "0")
caso("chico, pedido de cambio", "biblioteca", "1")
caso("grande, pedido de cambio (mapa)", "biblioteca_grande", "1")
caso("pregunta, no cambio", "biblioteca", "1", "Que hace la funcion calcular_multa en este proyecto?")
caso("proyecto de 1 archivo", "tienda", "1") if False else None
print("es_pedido_de_cambio:", [EA.es_pedido_de_cambio(x) for x in ["cambia la multa a 0.25 por dia", "hola como estas hoy amigo", "que hace este proyecto de verdad", "renombra buscar_por_autor a buscar_libros_por_autor"]])
# aplicar la llamada devuelta a una copia y pasar la prueba T1
r, o, root = caso("aplicar y probar T1", "biblioteca", "1")
call = json.loads(r.split('```json\n')[1].split('\n```')[0]); calls = [call] + o._claude_extra_tool_calls
for c in calls:
    p = os.path.join(root, c["parameters"]["path"]); s = open(p, encoding="utf-8").read()
    for e in c["parameters"].get("edits", []):
        assert s.count(e["old_str"]) == 1; s = s.replace(e["old_str"], e["new_str"])
    open(p, "w", encoding="utf-8").write(s)
print("prueba T1 tras aplicar las llamadas:", B.probar(root, B.PEDIDOS["T1"][3]))
