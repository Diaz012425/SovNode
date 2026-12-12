import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ)  # vive en scripts/ pero corre desde la raiz del proyecto
"""
medir_velocidad.py - Mide el techo REAL de velocidad de tus modelos de Ollama en ESTE computador.
No toca SovNode ni la nube. Costo: $0 (solo tiempo, unos 2-4 minutos).

Uso:
    python medir_velocidad.py                       -> usa el modelo general de SovNode
    python medir_velocidad.py qwen2.5:3b            -> otro modelo ya instalado
Que muestra: tu CPU/GPU/RAM, si Ollama usa CPU o GPU, velocidad de LEER el prompt (prefill) y de ESCRIBIR (decode),
el ancho de banda de memoria que eso implica, y el tiempo minimo de cada tipo de turno de SovNode.
"""
import json, os, random, string, subprocess, sys, time, urllib.request

EP = "http://localhost:11434"


def sh(cmd):
    try:
        return subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=20).stdout.strip()
    except Exception as e:
        return "(error: %s)" % e


def post(path, body, timeout=300):
    req = urllib.request.Request(EP + path, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def get(path):
    with urllib.request.urlopen(EP + path, timeout=10) as r:
        return json.loads(r.read().decode())


def medir(model, extra_opts, n_prompt_words=1100, n_out=60):
    pref = "".join(random.choice(string.ascii_lowercase) for _ in range(12))   # evita reutilizar cache de prefijo
    texto = (pref + " " + "def funcion_ejemplo(x): return x + 1\n" * (n_prompt_words // 8))
    o = {"num_predict": 1, "temperature": 0}
    o.update(extra_opts)
    r1 = post("/api/generate", {"model": model, "prompt": texto, "stream": False, "options": o, "keep_alive": "5m"})
    pre_tok, pre_s = r1.get("prompt_eval_count", 0), r1.get("prompt_eval_duration", 1) / 1e9
    o2 = {"num_predict": n_out, "temperature": 0}
    o2.update(extra_opts)
    r2 = post("/api/generate", {"model": model, "prompt": "Cuenta de uno a cien separado por comas: 1, 2, 3,", "stream": False,
                                "options": o2, "keep_alive": "5m"})
    dec_tok, dec_s = r2.get("eval_count", 0), r2.get("eval_duration", 1) / 1e9
    return (pre_tok / pre_s if pre_s else 0), (dec_tok / dec_s if dec_s else 0), pre_tok


def main():
    print("=== TU COMPUTADOR ===")
    print("CPU:", sh('wmic cpu get Name,NumberOfCores,NumberOfLogicalProcessors /format:list').replace("\n\n", " | ").replace("\n", " "))
    print("GPU:", sh('wmic path win32_VideoController get Name,AdapterRAM /format:list').replace("\n\n", " | ").replace("\n", " "))
    smi = sh("nvidia-smi --query-gpu=name,memory.total,memory.used --format=csv,noheader")
    print("nvidia-smi:", smi or "(no disponible)")
    print("RAM total (bytes):", sh("wmic computersystem get TotalPhysicalMemory /format:list").replace("\n", " "))
    cores = 0
    try:
        cores = int([l for l in sh("wmic cpu get NumberOfCores /format:list").splitlines() if "=" in l][0].split("=")[1])
    except Exception:
        pass
    def _tags():
        return {m["name"]: m for m in get("/api/tags").get("models", [])}
    try:
        tags = _tags()
    except Exception:
        print("\nOllama no esta corriendo: intento arrancarlo (ollama serve)...")
        try:
            env = dict(os.environ)
            env.update({"OLLAMA_NUM_PARALLEL": "2", "OLLAMA_MAX_LOADED_MODELS": "2"})     # igual que SovNode
            subprocess.Popen(["ollama", "serve"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env,
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except Exception as e:
            print("No pude arrancar Ollama:", e, "-> abrelo (o abre SovNode) y vuelve a correr este script."); return 2
        tags = None
        for _ in range(30):
            time.sleep(1)
            try:
                tags = _tags(); break
            except Exception:
                pass
        if tags is None:
            print("Ollama no respondio en 30 s. Abrelo manualmente y vuelve a correr el script."); return 2
    print("Modelos instalados:", ", ".join(sorted(tags)))
    model = sys.argv[1] if len(sys.argv) > 1 else "huihui_ai/qwen2.5-abliterate:7b-instruct"
    if model not in tags:
        print("Modelo no instalado:", model, "| instalados:", ", ".join(tags)); return 2
    size_gb = tags[model].get("size", 0) / 1e9
    print("\n=== MODELO: %s (%.1f GB en disco) ===" % (model, size_gb))
    configs = [("por defecto", {})]
    if cores:
        configs.append(("num_thread=%d (nucleos fisicos)" % cores, {"num_thread": cores}))
    res = []
    for nombre, opts in configs:
        try:
            medir(model, opts, 200, 8)       # calentamiento (carga el modelo)
            pre, dec, n = medir(model, opts)
            res.append((nombre, pre, dec, n))
            print("%-34s leer prompt: %6.1f tok/s (%d tok) | escribir: %5.1f tok/s" % (nombre, pre, n, dec))
        except Exception as e:
            print(nombre, "-> error:", e)
    print("\n=== Ollama dice (ollama ps) ===")
    print(sh("ollama ps"))
    if res:
        best = max(res, key=lambda r: r[2])
        pre, dec = max(r[1] for r in res), best[2]
        print("\n=== CONCLUSIONES (calculadas con TUS numeros) ===")
        if size_gb:
            print("Ancho de banda efectivo de memoria ~ %.0f GB/s  (tamano del modelo x velocidad de escritura)" % (size_gb * dec))
        print("Techo de escritura con este modelo: ~%.0f tok/s. Solo baja con un modelo mas pequeno, mas cuantizado o con menos tokens." % dec)
        print("Techo de lectura del prompt: ~%.0f tok/s. Solo sube con menos tokens, reutilizando el prefijo o con GPU." % pre)
        print("\nTiempo MINIMO estimado por tipo de turno en SovNode (sin contar carga del modelo):")
        for nom, tin, tout in (("chat corto (hola)", 150, 20), ("analizar un archivo (lector)", 1100, 150),
                               ("editar un archivo (tipografo: 2 llamadas)", 700 + 1000, 20 + 150)):
            print("  %-42s %5.1f s  (leer %d tok + escribir %d tok)" % (nom, tin / pre + tout / dec, tin, tout))
    print("\nPegame TODO este resultado.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
