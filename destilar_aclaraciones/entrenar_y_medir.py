"""PASO 2 (gratis, en tu CPU): entrena el "alumno" -- un clasificador chico -- con las etiquetas de Haiku y lo mide.
Medicion justa: el alumno se entrena SOLO con los pedidos nuevos; los 77 casos de oro (etiquetados a mano) nunca los ve.
Compara en esos 77: reglas de palabras (tipo_pedido), Haiku (el profesor) y el alumno. Guarda el modelo en modelo_aclaraciones.pkl.
Uso:  python entrenar_y_medir.py            (necesita: pip install scikit-learn)
      python entrenar_y_medir.py --simular  (SOLO para probar el script sin etiquetas reales: usa las reglas como profesor falso)"""
import os, sys, json, time, pickle
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI)); sys.path.insert(0, os.path.join(os.path.dirname(AQUI), "benchmarks")); sys.path.insert(0, os.path.join(os.path.dirname(AQUI), "src", "core"))
try:
    import numpy as np
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.model_selection import cross_val_predict, StratifiedKFold
except ImportError:
    sys.exit("Falta scikit-learn. Instala con:  python -m pip install scikit-learn")
import aclaraciones as A
import bench_aclaraciones as B

SIMULAR = "--simular" in sys.argv
oro_txt = [t for t, _ in B.CASOS]
oro_y = np.array([0 if p is None else 1 for _, p in B.CASOS])

if SIMULAR:
    print("*** MODO SIMULADO: el 'profesor' son las reglas de palabras, NO Haiku. Los numeros no valen; solo prueba que el script funciona. ***\n")
    nuevos = [l.strip() for l in open(os.path.join(AQUI, "pedidos_nuevos.txt"), encoding="utf-8") if l.strip()]
    et = {t: bool(A.tipo_pedido(t)) for t in nuevos + oro_txt}
else:
    ruta = os.path.join(AQUI, "etiquetas_haiku.jsonl")
    if not os.path.exists(ruta):
        sys.exit("No hay etiquetas. Corre primero:  python etiquetar_con_haiku.py")
    et = {}
    for l in open(ruta, encoding="utf-8"):
        d = json.loads(l)
        if d.get("pregunta") is not None:
            et[d["texto"]] = bool(d["pregunta"])
    nuevos = [t for t in et if t not in set(oro_txt)]

X = [t for t in nuevos if t in et]
y = np.array([1 if et[t] else 0 for t in X])
print(f"Entrenamiento: {len(X)} pedidos nuevos etiquetados por el profesor ({y.sum()} 'preguntar', {len(y) - y.sum()} 'no preguntar')")
if len(set(y)) < 2 or len(X) < 30:
    sys.exit("Muy pocas etiquetas o todas iguales: no se puede entrenar.")


def nuevo_modelo():
    return make_pipeline(TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), sublinear_tf=True),
                         LogisticRegression(C=10, max_iter=3000, class_weight="balanced"))


# 1) ¿cuanto se parece el alumno al profesor en pedidos que no vio? (validacion cruzada de 5 partes)
pred_cv = cross_val_predict(nuevo_modelo(), X, y, cv=StratifiedKFold(5, shuffle=True, random_state=0))
print(f"Acuerdo alumno-profesor en pedidos nuevos no vistos (5 partes): {(pred_cv == y).mean():.0%}")

# 2) en los 77 de oro (etiquetas humanas), con el mismo filtro gratis que usa la app
alumno = nuevo_modelo().fit(X, y)
filtro = np.array([A.vale_llamar(t) for t in oro_txt])
t0 = time.perf_counter()
p_alumno = np.where(filtro, alumno.predict(oro_txt), 0)
ms_por_pedido = (time.perf_counter() - t0) * 1000 / len(oro_txt)
p_reglas = np.array([1 if A.tipo_pedido(t) else 0 for t in oro_txt])
p_prof = np.array([(1 if et[t] else 0) if t in et else -1 for t in oro_txt])
n = len(oro_txt)
print(f"\nEn los {n} casos de oro (etiquetas humanas, ninguno usado para entrenar):")
print(f"  reglas de palabras : {(p_reglas == oro_y).sum()}/{n}   (ojo: las reglas se ajustaron mirando estos mismos casos)")
cubiertos = p_prof >= 0
print(f"  Haiku (profesor)   : {(p_prof[cubiertos] == oro_y[cubiertos]).sum()}/{cubiertos.sum()}" + ("" if SIMULAR else "   (~1 llamada por pedido)"))
print(f"  alumno (local)     : {(p_alumno == oro_y).sum()}/{n}   ({ms_por_pedido:.2f} ms por pedido, $0)")
for t, a, b in zip(oro_txt, oro_y, p_alumno):
    if a != b:
        print("    alumno falla:", "debia preguntar" if a else "no debia preguntar", "|", t[:90])

if not SIMULAR:
    with open(os.path.join(AQUI, "modelo_aclaraciones.pkl"), "wb") as f:
        pickle.dump(alumno, f)
    print("\nModelo guardado en modelo_aclaraciones.pkl (todavia NO esta conectado a SovNode).")
