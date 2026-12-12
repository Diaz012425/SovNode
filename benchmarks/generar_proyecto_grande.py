# -*- coding: utf-8 -*-
import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ)  # vive en benchmarks/ pero corre desde la raiz del proyecto
"""
generar_proyecto_grande.py -- Crea bench_mapa_proyectos/biblioteca_grande: la biblioteca de siempre (11 archivos)
+ ~45 modulos extra que parecen reales (registros, calculos, utilidades) y que NO afectan a las pruebas T1-T6.
Sirven de "paja" para ver si el mapa sigue encontrando los archivos correctos cuando el proyecto es grande.
Algunos modulos usan a proposito palabras parecidas a los pedidos (multa, isbn, limite, autor, guardar) como trampa.
Determinista: mismo resultado cada vez.   python generar_proyecto_grande.py
"""
import os, shutil, sys

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORIGEN = os.path.join(AQUI, "bench_mapa_proyectos", "biblioteca")
DESTINO = os.path.join(AQUI, "bench_mapa_proyectos", "biblioteca_grande")

# (modulo, Clase, plural, descripcion, [(campo, tipo, valor_por_defecto)], palabra_estado_ejemplo)
REGISTROS = [
    ("autores", "Autor", "Autores", "Fichas de autores", [("pais", "str", "''"), ("nacimiento", "int", "0"), ("seudonimo", "str", "''")], "vivo"),
    ("editoriales", "Editorial", "Editoriales", "Editoriales con las que trabaja la biblioteca", [("ciudad", "str", "''"), ("contacto", "str", "''"), ("descuento", "float", "0.0")], "activa"),
    ("sucursales", "Sucursal", "Sucursales", "Sucursales de la red", [("direccion", "str", "''"), ("telefono", "str", "''"), ("capacidad", "int", "0")], "abierta"),
    ("reservas", "Reserva", "Reservas", "Reservas de libros que estan prestados", [("isbn", "str", "''"), ("socio_id", "int", "0"), ("posicion", "int", "1")], "pendiente"),
    ("categorias", "Categoria", "Categorias", "Categorias tematicas del catalogo", [("padre", "str", "''"), ("color", "str", "'gris'"), ("orden", "int", "0")], "visible"),
    ("estantes", "Estante", "Estantes", "Estantes fisicos y su ubicacion", [("pasillo", "str", "'A'"), ("nivel", "int", "1"), ("capacidad", "int", "40")], "libre"),
    ("proveedores", "Proveedor", "Proveedores", "Proveedores de libros y equipos", [("telefono", "str", "''"), ("plazo_dias", "int", "15"), ("calificacion", "float", "0.0")], "activo"),
    ("adquisiciones", "Adquisicion", "Adquisiciones", "Pedidos de compra de libros nuevos", [("proveedor", "str", "''"), ("cantidad", "int", "1"), ("costo_unitario", "float", "0.0")], "solicitada"),
    ("donaciones", "Donacion", "Donaciones", "Libros donados por la comunidad", [("donante", "str", "''"), ("cantidad", "int", "1"), ("estado_fisico", "str", "'bueno'")], "recibida"),
    ("eventos", "Evento", "Eventos", "Actividades culturales de la biblioteca", [("fecha", "str", "''"), ("aforo", "int", "30"), ("sala", "str", "''")], "programado"),
    ("talleres", "Taller", "Talleres", "Talleres con cupo limitado", [("instructor", "str", "''"), ("cupo", "int", "15"), ("duracion_horas", "int", "2")], "abierto"),
    ("salas", "Sala", "Salas", "Salas de estudio reservables", [("piso", "int", "1"), ("puestos", "int", "6"), ("tiene_pantalla", "bool", "False")], "libre"),
    ("equipos", "Equipo", "Equipos", "Computadores, proyectores y otros equipos", [("serie", "str", "''"), ("ubicacion", "str", "''"), ("horas_uso", "int", "0")], "operativo"),
    ("pagos", "Pago", "Pagos", "Pagos registrados en caja", [("socio_id", "int", "0"), ("monto", "float", "0.0"), ("concepto", "str", "''")], "confirmado"),
    ("descuentos", "Descuento", "Descuentos", "Descuentos aplicables a cuotas y servicios", [("porcentaje", "float", "0.0"), ("codigo", "str", "''"), ("vigente_hasta", "str", "''")], "vigente"),
    ("carnets", "Carnet", "Carnets", "Carnets emitidos a socios", [("socio_id", "int", "0"), ("emitido", "str", "''"), ("vence", "str", "''")], "vigente"),
    ("horarios", "Horario", "Horarios", "Horarios de atencion por sucursal", [("dia", "str", "'lunes'"), ("abre", "str", "'08:00'"), ("cierra", "str", "'17:00'")], "regular"),
    ("personal", "Empleado", "Personal", "Bibliotecarios y administrativos", [("cargo", "str", "''"), ("sucursal", "str", "''"), ("salario_base", "float", "0.0")], "activo"),
    ("turnos", "Turno", "Turnos", "Turnos de trabajo del personal", [("empleado", "str", "''"), ("inicio", "str", "''"), ("fin", "str", "''")], "asignado"),
    ("encuestas", "Encuesta", "Encuestas", "Encuestas de satisfaccion", [("preguntas", "int", "5"), ("respuestas", "int", "0"), ("promedio", "float", "0.0")], "abierta"),
    ("sugerencias", "Sugerencia", "Sugerencias", "Sugerencias de compra enviadas por los socios", [("socio_id", "int", "0"), ("titulo_sugerido", "str", "''"), ("votos", "int", "0")], "nueva"),
    ("resenas", "Resena", "Resenas", "Resenas de libros escritas por socios", [("isbn", "str", "''"), ("estrellas", "int", "3"), ("texto", "str", "''")], "publicada"),
    ("listas_lectura", "ListaLectura", "ListasLectura", "Listas de lectura recomendadas", [("curador", "str", "''"), ("libros", "list", "[]"), ("publica", "bool", "True")], "publicada"),
    ("etiquetas", "Etiqueta", "Etiquetas", "Etiquetas libres para clasificar libros", [("usos", "int", "0"), ("sinonimos", "list", "[]"), ("oficial", "bool", "False")], "activa"),
    ("series", "Serie", "Series", "Sagas y colecciones de libros", [("volumenes", "int", "1"), ("completa", "bool", "False"), ("autor_principal", "str", "''")], "en_curso"),
    ("traducciones", "Traduccion", "Traducciones", "Traducciones disponibles de cada obra", [("idioma_origen", "str", "''"), ("traductor", "str", "''"), ("anio", "int", "0")], "publicada"),
    ("idiomas", "Idioma", "Idiomas", "Idiomas del catalogo", [("codigo", "str", "''"), ("libros", "int", "0"), ("rtl", "bool", "False")], "activo"),
    ("formatos", "FormatoLibro", "FormatosLibro", "Formatos fisicos y digitales", [("extension", "str", "''"), ("peso_mb", "float", "0.0"), ("requiere_lector", "bool", "False")], "disponible"),
    ("digitalizacion", "Digitalizacion", "Digitalizaciones", "Cola de libros por digitalizar", [("isbn", "str", "''"), ("paginas", "int", "0"), ("prioridad", "int", "3")], "en_cola"),
    ("restauracion", "Restauracion", "Restauraciones", "Libros en restauracion", [("isbn", "str", "''"), ("dano", "str", "''"), ("costo_estimado", "float", "0.0")], "en_taller"),
    ("inventario", "ConteoInventario", "ConteosInventario", "Conteos de inventario por estante", [("estante", "str", "''"), ("esperados", "int", "0"), ("encontrados", "int", "0")], "cerrado"),
    ("auditoria", "Hallazgo", "Hallazgos", "Hallazgos de las auditorias internas", [("area", "str", "''"), ("gravedad", "int", "1"), ("responsable", "str", "''")], "abierto"),
    ("bitacora", "Entrada", "Bitacora", "Bitacora de acciones del sistema", [("usuario", "str", "''"), ("accion", "str", "''"), ("momento", "str", "''")], "registrada"),
    ("mensajes_sms", "MensajeSms", "MensajesSms", "Mensajes de texto enviados a socios", [("telefono", "str", "''"), ("texto", "str", "''"), ("intentos", "int", "0")], "en_cola"),
    ("correo_masivo", "Campana", "Campanas", "Campanas de correo a los socios", [("asunto", "str", "''"), ("destinatarios", "int", "0"), ("abiertos", "int", "0")], "borrador"),
    ("permisos", "Rol", "Roles", "Roles y permisos del personal", [("permisos", "list", "[]"), ("nivel", "int", "1"), ("descripcion", "str", "''")], "activo"),
    ("sesiones", "Sesion", "Sesiones", "Sesiones iniciadas en los terminales", [("usuario", "str", "''"), ("terminal", "str", "''"), ("inicio", "str", "''")], "abierta"),
    ("convenios", "Convenio", "Convenios", "Convenios con colegios y universidades", [("institucion", "str", "''"), ("socios_cupo", "int", "0"), ("vence", "str", "''")], "vigente"),
    ("prestamo_interbibliotecario", "SolicitudExterna", "SolicitudesExternas", "Solicitudes de libros a otras bibliotecas", [("biblioteca_origen", "str", "''"), ("isbn", "str", "''"), ("dias_espera", "int", "0")], "enviada"),
    ("quejas", "Queja", "Quejas", "Quejas y reclamos de socios", [("socio_id", "int", "0"), ("motivo", "str", "''"), ("prioridad", "int", "2")], "abierta"),
]

PLANTILLA_REG = '''"""{desc}."""
from dataclasses import dataclass, field, asdict
from typing import Callable, Dict, List, Optional

ESTADOS = ("{estado}", "suspendido", "archivado")
MAXIMO_REGISTROS = {maximo}


@dataclass
class {clase}:
    id: int
    nombre: str
{campos}
    estado: str = "{estado}"

    def resumen(self) -> str:
        """Una linea para listados."""
        return "#%d %s [%s]" % (self.id, self.nombre, self.estado)

    def a_dict(self) -> dict:
        return asdict(self)

    def esta_activo(self) -> bool:
        return self.estado == "{estado}"


def validar_{snake}(e: {clase}) -> {clase}:
    """Revisa los datos de un registro de {snake}. Lanza ValueError si algo no cuadra."""
    if not e.nombre or not e.nombre.strip():
        raise ValueError("el nombre de {snake} no puede estar vacio")
    if e.estado not in ESTADOS:
        raise ValueError("estado no valido para {snake}: %s" % e.estado)
{validaciones}
    return e


class Registro{plural}:
    def __init__(self):
        self.items: Dict[int, {clase}] = {{}}
        self._siguiente = 1

    def agregar(self, nombre: str, **datos) -> {clase}:
        if len(self.items) >= MAXIMO_REGISTROS:
            raise ValueError("se alcanzo el maximo de {snake} (%d)" % MAXIMO_REGISTROS)
        e = validar_{snake}({clase}(self._siguiente, nombre, **datos))
        self.items[e.id] = e
        self._siguiente += 1
        return e

    def obtener(self, id: int) -> {clase}:
        if id not in self.items:
            raise KeyError("no existe {snake} %s" % id)
        return self.items[id]

    def quitar(self, id: int) -> bool:
        return self.items.pop(id, None) is not None

    def archivar(self, id: int) -> None:
        self.obtener(id).estado = "archivado"

    def listar(self, solo_activos: bool = True) -> List[{clase}]:
        return [e for e in self.items.values() if e.esta_activo() or not solo_activos]

    def filtrar(self, condicion: Callable[[{clase}], bool]) -> List[{clase}]:
        return [e for e in self.items.values() if condicion(e)]

    def buscar_por_nombre(self, texto: str) -> List[{clase}]:
        t = texto.lower().strip()
        return [e for e in self.items.values() if t in e.nombre.lower()]

    def contar(self) -> int:
        return len(self.items)

    def ordenar_por(self, campo: str, inverso: bool = False) -> List[{clase}]:
        return sorted(self.items.values(), key=lambda e: getattr(e, campo), reverse=inverso)

    def exportar(self) -> List[dict]:
        return [e.a_dict() for e in self.items.values()]

    def importar(self, filas: List[dict]) -> int:
        n = 0
        for f in filas:
            f = dict(f)
            id_ = int(f.pop("id", self._siguiente))
            e = {clase}(id_, **f)
            self.items[e.id] = e
            self._siguiente = max(self._siguiente, id_ + 1)
            n += 1
        return n

{extra}
'''


def _snake(clase):
    out = ""
    for i, ch in enumerate(clase):
        if ch.isupper() and i:
            out += "_"
        out += ch.lower()
    return out


def _validaciones(campos):
    v = []
    for nom, tipo, _ in campos:
        if tipo in ("int", "float") and nom not in ("anio", "nacimiento"):
            v.append('    if e.%s < 0:\n        raise ValueError("%s no puede ser negativo: %%s" %% e.%s)' % (nom, nom, nom))
        elif tipo == "str" and nom in ("telefono", "serie", "codigo"):
            v.append('    if e.%s and len(e.%s) > 40:\n        raise ValueError("%s demasiado largo")' % (nom, nom, nom))
    return "\n".join(v) if v else "    # sin reglas extra"


def _extra(clase, plural, snake, campos):
    num = [n for n, t, _ in campos if t in ("int", "float")]
    out = []
    if num:
        c = num[0]
        out.append('''    def total_%s(self) -> float:
        """Suma del campo %s en todos los registros activos."""
        return sum(e.%s for e in self.items.values() if e.esta_activo())

    def promedio_%s(self) -> float:
        act = [e for e in self.items.values() if e.esta_activo()]
        return sum(e.%s for e in act) / len(act) if act else 0.0''' % (c, c, c, c, c))
    out.append('''
    def informe(self) -> str:
        lineas = ["%s: %%d registros (%%d activos)" %% (self.contar(), len(self.listar()))]
        lineas += ["  " + e.resumen() for e in self.listar()[:20]]
        return "\\n".join(lineas)''' % plural)
    return "\n".join(out)


# ---------------------------------------------------------------- modulos "trampa": hablan de multas, isbn, limites, autores, guardado
EXTRAS = {}

EXTRAS["multas_historial"] = '''"""Historial de multas ya cobradas (solo estadisticas; el calculo vive en prestamos.py)."""
from typing import Dict, List, Tuple

MULTA_MAXIMA_HISTORICA = 25.0
UMBRAL_MOROSO_HABITUAL = 3


class HistorialMultas:
    def __init__(self):
        self.cobros: List[Tuple[int, float]] = []   # (socio_id, monto)

    def registrar(self, socio_id: int, monto: float) -> None:
        if monto < 0:
            raise ValueError("una multa cobrada no puede ser negativa")
        self.cobros.append((socio_id, round(monto, 2)))

    def total_cobrado(self) -> float:
        return round(sum(m for _, m in self.cobros), 2)

    def por_socio(self) -> Dict[int, float]:
        out: Dict[int, float] = {}
        for sid, m in self.cobros:
            out[sid] = round(out.get(sid, 0.0) + m, 2)
        return out

    def morosos_habituales(self) -> List[int]:
        veces: Dict[int, int] = {}
        for sid, _ in self.cobros:
            veces[sid] = veces.get(sid, 0) + 1
        return sorted(s for s, n in veces.items() if n >= UMBRAL_MOROSO_HABITUAL)

    def promedio_multa(self) -> float:
        return round(self.total_cobrado() / len(self.cobros), 2) if self.cobros else 0.0

    def mayor_multa(self) -> float:
        return max((m for _, m in self.cobros), default=0.0)


def multa_acumulada(montos: List[float]) -> float:
    """Suma de multas con tope historico por socio (usado solo en estadisticas)."""
    return min(round(sum(montos), 2), MULTA_MAXIMA_HISTORICA)


def resumen_multas(h: HistorialMultas) -> str:
    return "multas cobradas: %d, total %.2f, promedio %.2f" % (len(h.cobros), h.total_cobrado(), h.promedio_multa())
'''

EXTRAS["isbn_utils"] = '''"""Utilidades para mostrar y comparar ISBN (no valida: eso lo hace el catalogo si hace falta)."""
from typing import List


def digitos_isbn(isbn: str) -> str:
    """Quita guiones y espacios: '978-84-376' -> '97884376'."""
    return "".join(ch for ch in isbn if ch.isalnum())


def normalizar_isbn(isbn: str) -> str:
    return digitos_isbn(isbn).upper()


def formatear_isbn(isbn: str) -> str:
    """Formato legible para etiquetas impresas (solo cosmetico)."""
    d = normalizar_isbn(isbn)
    if len(d) == 13:
        return "%s-%s-%s-%s-%s" % (d[:3], d[3:5], d[5:9], d[9:12], d[12:])
    if len(d) == 10:
        return "%s-%s-%s-%s" % (d[:2], d[2:6], d[6:9], d[9:])
    return d


def mismo_isbn(a: str, b: str) -> bool:
    return normalizar_isbn(a) == normalizar_isbn(b)


def prefijo_editorial(isbn: str) -> str:
    d = normalizar_isbn(isbn)
    return d[3:5] if len(d) == 13 else d[:2]


def agrupar_por_prefijo(isbns: List[str]) -> dict:
    out: dict = {}
    for i in isbns:
        out.setdefault(prefijo_editorial(i), []).append(normalizar_isbn(i))
    return out


def codigo_barras_texto(isbn: str) -> str:
    """Texto que se imprime bajo el codigo de barras."""
    return "ISBN " + formatear_isbn(isbn)
'''

EXTRAS["limites"] = '''"""Limites de uso de servicios secundarios (salas, equipos, reservas). Los prestamos NO se controlan aqui."""
LIMITE_RESERVAS = {"estudiante": 2, "docente": 5, "publico": 1}
LIMITE_SALAS_SEMANA = {"estudiante": 3, "docente": 6, "publico": 0}
LIMITE_EQUIPOS_DIA = 2
MAX_HORAS_SALA = 4


def limite_reservas(tipo_socio: str) -> int:
    """Cuantas reservas en espera puede tener un socio."""
    return LIMITE_RESERVAS.get(tipo_socio, 1)


def limite_salas(tipo_socio: str) -> int:
    return LIMITE_SALAS_SEMANA.get(tipo_socio, 0)


def puede_reservar(tipo_socio: str, reservas_actuales: int) -> bool:
    return reservas_actuales < limite_reservas(tipo_socio)


def puede_usar_sala(tipo_socio: str, usos_semana: int, horas: int) -> bool:
    if horas > MAX_HORAS_SALA:
        return False
    return usos_semana < limite_salas(tipo_socio)


def puede_usar_equipo(usos_hoy: int) -> bool:
    return usos_hoy < LIMITE_EQUIPOS_DIA


def descripcion_limites(tipo_socio: str) -> str:
    return "reservas: %d, salas por semana: %d, equipos por dia: %d" % (
        limite_reservas(tipo_socio), limite_salas(tipo_socio), LIMITE_EQUIPOS_DIA)
'''

EXTRAS["respaldo"] = '''"""Copias de seguridad genericas en JSON (no conoce el formato de la biblioteca)."""
import json
import os
import shutil
from datetime import datetime

CARPETA_RESPALDOS = "respaldos"
MAX_COPIAS = 5


def _nombre(base: str) -> str:
    return "%s_%s.json" % (base, datetime.now().strftime("%Y%m%d_%H%M%S"))


def guardar_respaldo(datos: dict, base: str = "biblioteca", carpeta: str = CARPETA_RESPALDOS) -> str:
    os.makedirs(carpeta, exist_ok=True)
    ruta = os.path.join(carpeta, _nombre(base))
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False, indent=2)
    limpiar_viejos(base, carpeta)
    return ruta


def listar_respaldos(base: str = "biblioteca", carpeta: str = CARPETA_RESPALDOS) -> list:
    if not os.path.isdir(carpeta):
        return []
    return sorted(f for f in os.listdir(carpeta) if f.startswith(base + "_") and f.endswith(".json"))


def limpiar_viejos(base: str = "biblioteca", carpeta: str = CARPETA_RESPALDOS) -> int:
    viejos = listar_respaldos(base, carpeta)[:-MAX_COPIAS]
    for v in viejos:
        os.remove(os.path.join(carpeta, v))
    return len(viejos)


def leer_respaldo(nombre: str, carpeta: str = CARPETA_RESPALDOS) -> dict:
    with open(os.path.join(carpeta, nombre), encoding="utf-8") as f:
        return json.load(f)


def copiar_a(destino: str, nombre: str, carpeta: str = CARPETA_RESPALDOS) -> str:
    os.makedirs(destino, exist_ok=True)
    return shutil.copy(os.path.join(carpeta, nombre), destino)
'''

EXTRAS["configuracion"] = '''"""Configuracion de la aplicacion (valores por defecto y lectura de variables de entorno)."""
import os

DEFAULTS = {
    "nombre_biblioteca": "Biblioteca Central",
    "moneda": "USD",
    "idioma": "es",
    "dias_aviso_vencimiento": 2,
    "formato_fecha": "%Y-%m-%d",
    "carpeta_datos": "datos",
}


def obtener(clave: str, defecto=None):
    """Busca primero en el entorno (BIBLIO_<CLAVE>) y luego en DEFAULTS."""
    env = os.environ.get("BIBLIO_" + clave.upper())
    if env is not None:
        base = DEFAULTS.get(clave)
        if isinstance(base, int):
            try:
                return int(env)
            except ValueError:
                return base
        return env
    return DEFAULTS.get(clave, defecto)


def todas() -> dict:
    return {k: obtener(k) for k in DEFAULTS}


def ruta_datos(nombre: str) -> str:
    return os.path.join(obtener("carpeta_datos"), nombre)


def moneda_simbolo() -> str:
    return {"USD": "$", "EUR": "EUR ", "PAB": "B/."}.get(obtener("moneda"), "")


def formatear_monto(monto: float) -> str:
    return "%s%.2f" % (moneda_simbolo(), monto)
'''

EXTRAS["estadisticas"] = '''"""Estadisticas simples sobre listas de numeros y conteos (sin dependencias)."""
from collections import Counter
from typing import Dict, Iterable, List


def media(valores: Iterable[float]) -> float:
    v = list(valores)
    return sum(v) / len(v) if v else 0.0


def mediana(valores: Iterable[float]) -> float:
    v = sorted(valores)
    if not v:
        return 0.0
    m = len(v) // 2
    return v[m] if len(v) % 2 else (v[m - 1] + v[m]) / 2


def desviacion(valores: Iterable[float]) -> float:
    v = list(valores)
    if len(v) < 2:
        return 0.0
    mu = media(v)
    return (sum((x - mu) ** 2 for x in v) / (len(v) - 1)) ** 0.5


def top(contador: Dict[str, int], n: int = 5) -> List[tuple]:
    return Counter(contador).most_common(n)


def histograma(valores: Iterable[float], cajas: int = 5) -> List[int]:
    v = list(valores)
    if not v:
        return [0] * cajas
    lo, hi = min(v), max(v)
    ancho = (hi - lo) / cajas or 1
    out = [0] * cajas
    for x in v:
        out[min(int((x - lo) / ancho), cajas - 1)] += 1
    return out


def porcentaje(parte: float, total: float) -> float:
    return round(100.0 * parte / total, 1) if total else 0.0


def crecimiento(anterior: float, actual: float) -> float:
    return round(100.0 * (actual - anterior) / anterior, 1) if anterior else 0.0
'''

EXTRAS["exportador_csv"] = '''"""Exporta listas de diccionarios a CSV."""
import csv
import io
from typing import Iterable, List


def a_csv(filas: List[dict], columnas: List[str] = None) -> str:
    if not filas:
        return ""
    columnas = columnas or list(filas[0].keys())
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=columnas, extrasaction="ignore", lineterminator="\\n")
    w.writeheader()
    for f in filas:
        w.writerow(f)
    return buf.getvalue()


def guardar_csv(ruta: str, filas: List[dict], columnas: List[str] = None) -> int:
    texto = a_csv(filas, columnas)
    with open(ruta, "w", encoding="utf-8", newline="") as f:
        f.write(texto)
    return len(filas)


def leer_csv(ruta: str) -> List[dict]:
    with open(ruta, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def columnas_de(filas: Iterable[dict]) -> List[str]:
    vistas: List[str] = []
    for f in filas:
        for k in f:
            if k not in vistas:
                vistas.append(k)
    return vistas
'''

EXTRAS["lectores_autores"] = '''"""Relacion entre autores y socios que los siguen (avisos de novedades). Usa el catalogo solo para leer."""
from typing import Dict, List, Set

from catalogo import Catalogo


class SeguimientoAutores:
    def __init__(self):
        self.seguidores: Dict[str, Set[int]] = {}

    def seguir(self, autor: str, socio_id: int) -> None:
        self.seguidores.setdefault(autor.lower().strip(), set()).add(socio_id)

    def dejar_de_seguir(self, autor: str, socio_id: int) -> None:
        self.seguidores.get(autor.lower().strip(), set()).discard(socio_id)

    def a_quien_avisar(self, autor: str) -> List[int]:
        return sorted(self.seguidores.get(autor.lower().strip(), set()))

    def autores_seguidos(self, socio_id: int) -> List[str]:
        return sorted(a for a, s in self.seguidores.items() if socio_id in s)


def autores_del_catalogo(catalogo: Catalogo) -> List[str]:
    return sorted({l.autor for l in catalogo.libros.values()})


def novedades_para(seg: SeguimientoAutores, catalogo: Catalogo, socio_id: int, desde_anio: int) -> List[str]:
    """Libros nuevos (por anio) de los autores que sigue el socio."""
    nombres = [a.lower() for a in seg.autores_seguidos(socio_id)]
    out = []
    for l in catalogo.libros.values():
        if l.anio >= desde_anio and any(n in l.autor.lower() for n in nombres):
            out.append("%s (%d)" % (l.titulo, l.anio))
    return sorted(out)
'''

EXTRAS["recordatorios"] = '''"""Recordatorios de devolucion para socios (arma los textos; el envio lo hacen otros modulos)."""
from datetime import date
from typing import List

from fechas import dias_entre, formatear
from prestamos import GestorPrestamos
from socios import RegistroSocios

DIAS_AVISO = 2


def textos_de_aviso(gestor: GestorPrestamos, socios: RegistroSocios, hoy: date) -> List[tuple]:
    """Lista de (email, texto) para prestamos que vencen pronto."""
    out = []
    for p in gestor.activos():
        faltan = dias_entre(hoy, p.vence)
        if 0 <= faltan <= DIAS_AVISO:
            s = socios.obtener(p.socio_id)
            out.append((s.email, "Hola %s: tu prestamo del libro %s vence el %s." % (s.nombre, p.isbn, formatear(p.vence))))
    return out


def texto_vencido(nombre: str, isbn: str, dias: int) -> str:
    return "Hola %s: el libro %s esta vencido hace %d dias." % (nombre, isbn, dias)


def cantidad_avisos(gestor: GestorPrestamos, socios: RegistroSocios, hoy: date) -> int:
    return len(textos_de_aviso(gestor, socios, hoy))
'''

EXTRAS["busqueda_avanzada"] = '''"""Busqueda por varios criterios sobre el catalogo (lee, no modifica)."""
from typing import List, Optional

from catalogo import Catalogo
from modelos import Libro


def buscar(catalogo: Catalogo, texto: str = "", desde: Optional[int] = None, hasta: Optional[int] = None,
           etiqueta: Optional[str] = None, solo_con_copias: bool = False) -> List[Libro]:
    t = texto.lower().strip()
    out = []
    for l in catalogo.libros.values():
        if t and t not in l.titulo.lower() and t not in l.autor.lower():
            continue
        if desde is not None and l.anio < desde:
            continue
        if hasta is not None and l.anio > hasta:
            continue
        if etiqueta and etiqueta not in l.etiquetas:
            continue
        if solo_con_copias and l.copias <= 0:
            continue
        out.append(l)
    return sorted(out, key=lambda l: (l.titulo.lower(), l.anio))


def decadas(catalogo: Catalogo) -> dict:
    out: dict = {}
    for l in catalogo.libros.values():
        out.setdefault(l.anio // 10 * 10, []).append(l.titulo)
    return dict(sorted(out.items()))


def mas_antiguo(catalogo: Catalogo) -> Optional[Libro]:
    return min(catalogo.libros.values(), key=lambda l: l.anio, default=None)
'''


def generar():
    if os.path.isdir(DESTINO):
        shutil.rmtree(DESTINO)
    shutil.copytree(ORIGEN, DESTINO, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    n = 0
    for mod, clase, plural, desc, campos, estado in REGISTROS:
        snake = _snake(clase)
        txt = PLANTILLA_REG.format(
            desc=desc, estado=estado, maximo=500 + 37 * (n % 7), clase=clase, plural=plural, snake=snake,
            campos="\n".join("    %s: %s = %s" % (nom, tipo if tipo != "list" else "list", ("field(default_factory=list)" if tipo == "list" else dflt)) for nom, tipo, dflt in campos),
            validaciones=_validaciones(campos), extra=_extra(clase, plural, snake, campos)).rstrip() + "\n"
        compile(txt, mod + ".py", "exec")
        open(os.path.join(DESTINO, mod + ".py"), "w", encoding="utf-8").write(txt)
        n += 1
    for mod, txt in EXTRAS.items():
        compile(txt, mod + ".py", "exec")
        open(os.path.join(DESTINO, mod + ".py"), "w", encoding="utf-8").write(txt)
    archivos = [f for f in os.listdir(DESTINO) if f.endswith(".py")]
    kb = sum(os.path.getsize(os.path.join(DESTINO, f)) for f in archivos) / 1024
    print("biblioteca_grande: %d archivos, %.0f KB -> %s" % (len(archivos), kb, DESTINO))


if __name__ == "__main__":
    generar()
