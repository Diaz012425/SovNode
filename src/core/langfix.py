# -*- coding: utf-8 -*-
"""langfix.py -- Todo en ingles para quien usa SovNode en ingles (4-dic-2026).

Mucho texto interno de SovNode (la Terminal, los pasos del panel "Trabajo", los avisos) se escribio solo en español. Este modulo lo
traduce AL MOSTRARLO cuando el idioma de la interfaz es English. No toca el codigo que lo produce ni lo que se guarda en disco.

Como traduce (en orden):
  1. REGLAS: frases completas conocidas (las de la Terminal), con huecos para nombres y numeros.
  2. ETIQUETAS: [CALIDAD] -> [QUALITY], [PROYECTO] -> [PROJECT]...
  3. GLOSARIO: frases cortas que se repiten ("camino normal" -> "normal path") para lo que quede.
Lo que ninguna regla conoce queda como estaba (mejor español entendible que un ingles inventado). `cobertura()` mide cuanto queda
en español en un texto de prueba, para saber que falta. Nunca lanza."""
from __future__ import annotations

import re
from typing import Iterable, List, Tuple

_INGLES = False


def poner_idioma(lang: str) -> None:
    global _INGLES
    _INGLES = str(lang or "").strip().lower() in ("english", "en", "inglés", "ingles")


def ingles() -> bool:
    return _INGLES


# 7-dic: la TERMINAL sigue el idioma del pedido (prompt) y no el de la interfaz. None = sin turno todavia (manda la interfaz).
_TURNO = None


def poner_idioma_turno(lang) -> None:
    """Idioma del pedido actual (el que ya detecta el orquestador). None vuelve a mandar la interfaz."""
    global _TURNO
    if lang is None:
        _TURNO = None
        return
    _TURNO = str(lang or "").strip().lower() in ("english", "en", "inglés", "ingles")


def ingles_log() -> bool:
    return _INGLES if _TURNO is None else _TURNO


ETIQUETAS = {
    "CALIDAD": "QUALITY", "PROYECTO": "PROJECT", "OJOS": "EYES", "EDICION": "EDIT", "REVISION PAGINA": "PAGE CHECK",
    "REVISION": "CHECK", "MEDIDA": "METRIC", "ALARMA": "ALERT", "PASO": "STEP", "MODELO CHICO": "SMALL MODEL", "MODELO": "MODEL",
    "HALLAZGO": "RESULT", "HECHOS": "FACTS", "CLASIFICADOR": "CLASSIFIER", "CARRIL UNICO": "SINGLE PASS", "ESTILO": "STYLE",
    "TIEMPO": "TIME", "SEGUIMIENTO": "FOLLOW-UP", "MEMORIA": "MEMORY", "ANADIDOR": "ADDER", "LECTOR": "READER",
    "RESUMEN": "SUMMARY", "TIPOGRAFO": "LAYOUT", "EMPAQUETADOR": "PACKER", "VERIFICACION": "VERIFY", "PRESUPUESTO": "BUDGET",
    "IMAGEN": "IMAGE", "ESTILOS": "STYLES", "LIBRETA": "NOTEBOOK",
}

# (español con huecos, ingles con \1 \2...). Los huecos (.+?) toman nombres, numeros y detalles.
REGLAS: List[Tuple[str, str]] = [
    # --- carril de proyecto (lo que mas se ve)
    (r"\[CALIDAD\] guia de calidad de codigo añadida \((\d+) caracteres\)", r"[QUALITY] code quality guide added (\1 chars)"),
    (r"\[CALIDAD\] guias de chat \(diseno/juego HTML/presupuesto\) añadidas \((\d+) caracteres\)", r"[QUALITY] chat guides (design/HTML game/budget) added (\1 chars)"),
    (r"\[CALIDAD\] lista que debe cumplir: (.*)", r"[QUALITY] checklist it must meet: \1"),
    (r"\[ESTILO\] guia visual añadida al pedido \((\d+) caracteres\)", r"[STYLE] visual guide added to the request (\1 chars)"),
    (r"\[PROYECTO\] escribiendo el proyecto en una sola llamada al modelo \(una pagina 3D suele tardar 30-60 s\)", r"[PROJECT] writing the whole project in a single model call (a 3D page usually takes 30-60 s)"),
    (r"\[PROYECTO\] \(chat\) (\d+) archivo\(s\), (\d+) llamada\(s\) al modelo, errores sin resolver: (\d+)", r"[PROJECT] (chat) \1 file(s), \2 model call(s), unresolved errors: \3"),
    (r"\[PROYECTO\] (\d+) archivo\(s\), (\d+) llamada\(s\) al modelo, errores de Python sin resolver: (\d+) \(no incluye defectos visuales\)", r"[PROJECT] \1 file(s), \2 model call(s), unresolved Python errors: \3 (visual defects not included)"),
    (r"\[PROYECTO\] la respuesta se corto; pidiendo continuar \((.+?)\)", r"[PROJECT] the reply was cut off; asking it to continue (\1)"),
    (r"\[PROYECTO\] no se pudo completar; camino normal", r"[PROJECT] could not finish; normal path"),
    (r"\[PROYECTO\] la revision de Python encontro (\d+) problema\(s\): (.*?); 1 llamada de correccion", r"[PROJECT] the Python check found \1 problem(s): \2; 1 fix call"),
    (r"\[PROYECTO\] no quedo un archivo valido \((.*)\); camino normal", r"[PROJECT] no valid file came out (\1); normal path"),
    (r"\[PROYECTO\] nombre del archivo: (.+?) \(sin pisar archivos que ya existen\)", r"[PROJECT] file name: \1 (without overwriting existing files)"),
    (r"\[PROYECTO\] pasada de arte \((.+?)\): 1 llamada extra solo para lo visual", r"[PROJECT] art pass (\1): 1 extra call just for the visuals"),
    (r"\[PROYECTO\] pasada de arte (.+?): aceptada", r"[PROJECT] art pass \1: accepted"),
    (r"\[PROYECTO\] pasada de arte (.+?): rechazada, queda la 1a version", r"[PROJECT] art pass \1: rejected, the first version stays"),
    (r"\[PROYECTO\] la correccion rompia la pagina \((.*)\); se conserva la version anterior", r"[PROJECT] the fix broke the page (\1); keeping the previous version"),
    (r"\[PROYECTO\] la pagina da error al ejecutarse: (.*)", r"[PROJECT] the page fails when run: \1"),
    (r"\[PROYECTO\] arreglo gratis: el modelo escribio su propia copia de (\w+); la borre \(sin llamada extra\) y uso la real", r"[PROJECT] free fix: the model wrote its own copy of \1; removed it (no extra call) and used the real one"),
    (r"\[CARRIL UNICO\] una sola llamada sin herramientas: el modelo devolvio el archivo completo y Python lo reviso\.?", r"[SINGLE PASS] one call without tools: the model returned the whole file and Python checked it."),
    (r"\[CARRIL UNICO\] (\d+) archivo\(s\) validados: (.*)", r"[SINGLE PASS] \1 file(s) validated: \2"),
    (r"\[CARRIL UNICO\] sigue sin servir \((.*)\); camino normal", r"[SINGLE PASS] still not usable (\1); normal path"),
    (r"\[CLASIFICADOR\] el modelo entendio el pedido como: (.*)", r"[CLASSIFIER] the model read the request as: \1"),
    (r"\[CLASIFICADOR\] el modelo decidio: pagina web \((.*)\)", r"[CLASSIFIER] the model decided: web page (\1)"),
    (r"\[CLASIFICADOR\] el modelo decidio: no es pagina web \((.*)\)", r"[CLASSIFIER] the model decided: not a web page (\1)"),
    (r"\[PROMPT\] sistema (\d+) car\. \((.*?)\) \| pedido (\d+) car\. \| adjunto (\d+) car\. \| guia del kit en el prompt: SI", r"[PROMPT] system \1 chars (\2) | request \3 chars | attachment \4 chars | kit guide in the prompt: YES"),
    (r"\[PROMPT\] sistema (\d+) car\. \((.*?)\) \| pedido (\d+) car\. \| adjunto (\d+) car\. \| guia del kit en el prompt: NO", r"[PROMPT] system \1 chars (\2) | request \3 chars | attachment \4 chars | kit guide in the prompt: NO"),
    (r"\[KIT\] a medida: (\d+) KB de (\d+) KB \(funciones: (.*?)\)", r"[KIT] tailored: \1 KB of \2 KB (functions: \3)"),
    (r"\[KIT\] (.+?): tema propio, letra del sistema", r"[KIT] \1: own theme, system font"),
    (r"\[KIT\] (.+?): tema (.+?), letra (.+)", r"[KIT] \1: theme \2, font \3"),
    (r"\[KIT\] (.+?): usa (\d+) clases sn- y (\d+) atributos data-sn-; iconos del kit: (\d+)(.*?); kit inyectado: SI; (\d+) car\. en total", r"[KIT] \1: uses \2 sn- classes and \3 data-sn- attributes; kit icons: \4\5; kit injected: YES; \6 chars in total"),
    (r"\[KIT\] (.+?): usa (\d+) clases sn- y (\d+) atributos data-sn-; iconos del kit: (\d+)(.*?); kit inyectado: NO; (\d+) car\. en total", r"[KIT] \1: uses \2 sn- classes and \3 data-sn- attributes; kit icons: \4\5; kit injected: NO; \6 chars in total"),
    (r"\[HALLAZGO\] Archivo escrito exitosamente en '(.+?)' \((\d+) bytes\)\.", r"[RESULT] File written successfully to '\1' (\2 bytes)."),
    (r"\[REVISION\] post-edicion limpia \(sintaxis y nombres OK\)", r"[CHECK] clean after the edit (syntax and names OK)"),
    (r"\[REVISION\] no se pudo ejecutar: (.*)", r"[CHECK] could not run: \1"),
    (r"\[REVISION\] nombre viejo todavia en uso tras la edicion: (.*)", r"[CHECK] old name still in use after the edit: \1"),
    (r"\[REVISION\] funcion nueva sin usar \((.*?)\): se pide conectarla en este turno", r"[CHECK] new function not used (\1): asking to wire it up this turn"),
    (r"\[REVISION\] el juego no funciona al ejecutarlo: se pide corregir la causa en este turno", r"[CHECK] the game doesn't work when run: asking to fix the cause this turn"),
    (r"\[REVISION PAGINA\] (.+?): corregido: (.*)", r"[PAGE CHECK] \1: fixed: \2"),
    (r"\[REVISION PAGINA\] (.+?): aviso: el CSS define (.+?) pero el HTML no la usa", r"[PAGE CHECK] \1: note: the CSS defines \2 but the HTML doesn't use it"),
    (r"\[REVISION PAGINA\] (.+?): aviso: (.*)", r"[PAGE CHECK] \1: note: \2"),
    (r"ejemplo: se quitaron (\d+) etiquetas \(ejemplo\); el pie ya avisa que los datos son de ejemplo", r"sample: removed \1 '(sample)' labels; the footer already says the data is sample data"),
    (r"\[MEDIDA\] Explicacion escrita junto con la edicion -- se omite la llamada de cierre\.", r"[METRIC] Explanation written together with the edit -- the closing call is skipped."),
    (r"\[MEDIDA\] Presupuesto alto: se hace la llamada de cierre para explicar los cambios en palabras\.", r"[METRIC] High budget: making the closing call to explain the changes in words."),
    (r"\[MEDIDA\] Cierre local: edicion exitosa y revision limpia -- se omite la llamada de confirmacion\.", r"[METRIC] Local close: edit succeeded and the check is clean -- the confirmation call is skipped."),
    (r"\[MEDIDA\] Deshacer local: se restaura la copia previa del archivo, sin llamar al modelo\.", r"[METRIC] Local undo: restoring the previous copy of the file without calling the model."),
    (r"\[MEDIDA\] Lectura automatica del proyecto: (\d+) archivo\(s\) leidos en esta misma pasada \(evita una pasada por archivo\)\.", r"[METRIC] Automatic project read: \1 file(s) read in this same pass (avoids one pass per file)."),
    (r"\[MEDIDA\] Lectura automatica: un solo archivo de codigo en el workspace, leido en la misma pasada\.", r"[METRIC] Automatic read: a single code file in the workspace, read in the same pass."),
    (r"\[MEDIDA\] Contexto del cierre compactado: (\d+) -> (\d+) caracteres \(lecturas previas del archivo omitidas\)", r"[METRIC] Closing context compacted: \1 -> \2 chars (earlier reads of the file left out)"),
    (r"\[MEDIDA\] Resultados viejos de herramientas recortados: (\d+) -> (\d+) caracteres", r"[METRIC] Old tool results trimmed: \1 -> \2 chars"),
    (r"\[MEDIDA\] Queja de comportamiento sin archivo: se asume (.*)", r"[METRIC] Behavior complaint with no file named: assuming \1"),
    (r"\[MEDIDA\] (.+?) \| (.+?) \| ([\d.]+)s \| ENTRADA (\d+) nuevos \+ (\d+) de cache \+ (\d+) escritos en cache \| SALIDA (\d+) = (\d+) visibles \+ (\d+) pensamiento \((\d+)% del tope\) \| texto util (\d+) car\. \| fin: (\S+) \| thinking enviado: (\S+) \| bloques: (.*?) \| SESION: (\d+) llamadas, salida (\d+) \(pensamiento (\d+)\)",
     r"[METRIC] \1 | \2 | \3s | INPUT \4 new + \5 from cache + \6 written to cache | OUTPUT \7 = \8 visible + \9 thinking (\10% of the cap) | useful text \11 chars | end: \12 | thinking sent: \13 | blocks: \14 | SESSION: \15 calls, output \16 (thinking \17)"),
    (r"\[MEDIDA\] (.+?) \| (.+?) \| ([\d.]+)s \| ENTRADA (\d+) nuevos \+ (\d+) de cache \| SALIDA (\d+) = (\d+) visibles \+ (\d+) pensamiento \((\d+)% del tope\) \| texto util (\d+) car\. \| fin: (\S+) \| thinking enviado: (\S+) \| bloques: (.*?) \| SESION: (\d+) llamadas, salida (\d+) \(pensamiento (\d+)\)",
     r"[METRIC] \1 | \2 | \3s | INPUT \4 new + \5 from cache | OUTPUT \6 = \7 visible + \8 thinking (\9% of the cap) | useful text \10 chars | end: \11 | thinking sent: \12 | blocks: \13 | SESSION: \14 calls, output \15 (thinking \16)"),
    (r"\[ALARMA\] (.+?): salida grande: (\d+) tokens facturados -> detalle en (.*)", r"[ALERT] \1: large output: \2 billed tokens -> details in \3"),
    (r"\[ALARMA\] Tope duro de costo del turno alcanzado \((.+?)\): no se hace otra llamada\.", r"[ALERT] Hard cost cap for this turn reached (\1): no more calls."),
    (r"\[ALARMA\] Este turno ya costo (\S+) \(aviso a (\S+), tope duro (\S+)\) y va en la pasada (.*)", r"[ALERT] This turn already cost \1 (warning at \2, hard cap \3) and is on pass \4"),
    (r"\[TIEMPO\] turno (\d+) s en total: (\d+) s esperando al modelo \((\d+) llamadas\) y (\d+) s en el resto \(Python, disco, pantalla, voz\)", r"[TIME] turn \1 s in total: \2 s waiting for the model (\3 calls) and \4 s for everything else (Python, disk, screen, voice)"),
    (r"\[SEGUIMIENTO\] tu mensaje se aplica al ultimo archivo: (.*)", r"[FOLLOW-UP] your message applies to the last file: \1"),
    (r"\[MODELO CHICO\] pedido corto y simple de codigo -> (.+?) \(en vez de (.+?)\)", r"[SMALL MODEL] short, simple code request -> \1 (instead of \2)"),
    (r"\[VERIFICACION\] turno del carril: se omite la llamada Verify \(Python ya reviso el resultado\)", r"[VERIFY] lane turn: the Verify call is skipped (Python already checked the result)"),
    (r"\[PLUGINS\] activos para este pedido: (.*)", r"[PLUGINS] active for this request: \1"),
    (r"\[PLUGINS\] instalados: (.*?); ninguno aplica a este pedido \(no menciona su tema\)", r"[PLUGINS] installed: \1; none applies to this request (it doesn't mention their topic)"),
    (r"\[SPRITES\] la imagen no se recorta: el pedido no parece un juego \((.*)\)", r"[SPRITES] the image isn't cut: the request doesn't look like a game (\1)"),
    (r"\[SPRITES\] no se pudo preparar la hoja \((.*)\); camino normal", r"[SPRITES] couldn't prepare the sheet (\1); normal path"),
    (r"\[SPRITES\] recortados en el workspace: (.*?); el juego usa el kit de plataformas \(sn_plataformas\.js\): el modelo solo escribe el nivel", r"[SPRITES] cut into the workspace: \1; the game uses the platformer kit (sn_plataformas.js): the model only writes the level"),
    (r"\[SPRITES\] recortados en el workspace: (.*?); el pedido sigue al carril de proyecto con esas rutas", r"[SPRITES] cut into the workspace: \1; the request goes to the project lane with those paths"),
    # --- ojos (revision visual)
    (r"\[OJOS\] abriendo la pagina escondida, sacando una captura y mirandola contra la lista de calidad", r"[EYES] opening the page hidden, taking a screenshot and checking it against the checklist"),
    (r"\[OJOS\] pagina web: sacando capturas \(escritorio por scroll \+ movil\) y mirandolas contra la lista de calidad", r"[EYES] web page: taking screenshots (desktop by scrolling + mobile) and checking them against the checklist"),
    (r"\[OJOS\] corregido tras mirar las? capturas?: (\S+) detalles visuales", r"[EYES] fixed after looking at the screenshot(s): \1 visual details"),
    (r"\[OJOS\] corregido tras mirar las? capturas?: (.*)", r"[EYES] fixed after looking at the screenshot(s): \1"),
    (r"(?i)^(\s*)abriendo la pagina escondida, sacando una captura y mirandola contra la lista de calidad", r"\1Opening the page hidden, taking a screenshot and checking it against the checklist"),
    (r"(?i)^(\s*)pagina web: sacando capturas \(escritorio por scroll \+ movil\) y mirandolas contra la lista de calidad", r"\1Web page: taking screenshots (desktop by scrolling + mobile) and checking them against the checklist"),
    (r"\[ALARMA\] (.+?): prompt grande: (\d+) tokens de entrada", r"[ALERT] \1: large prompt: \2 input tokens"),
    (r"^(.+?): prompt grande: (\d+) tokens de entrada", r"\1: large prompt: \2 input tokens"),
    (r"\(chat\) (\d+) archivo\(s\), (\d+) (?:llamada\(s\) al modelo|model call\(s\)), (?:errores sin resolver|unresolved errors): (\d+)", r"(chat) \1 file(s), \2 model call(s), unresolved errors: \3"),
    (r"\[OJOS\] lista (?:del pedido )?vista en las? capturas?: (.*)", r"[EYES] checklist seen in the screenshot(s): \1"),
    (r"\[OJOS\] el modelo miro las? capturas? y no encontro defectos visuales claros", r"[EYES] the model looked at the screenshot(s) and found no clear visual defects"),
    (r"\[OJOS\] la correccion visual no paso la revision \((.*)\); se conserva la version anterior", r"[EYES] the visual fix failed the check (\1); keeping the previous version"),
    (r"\[OJOS\] segunda vuelta gratis: medidas sin defectos tras corregir; no se llama otra vez al modelo", r"[EYES] free second round: no defects measured after the fix; the model isn't called again"),
    (r"\[OJOS\] no se pudo sacar una captura util de la pagina; se omite la revision visual", r"[EYES] couldn't take a useful screenshot of the page; skipping the visual check"),
    (r"\[OJOS\] no se pudieron sacar capturas utiles; se omite la revision visual", r"[EYES] couldn't take useful screenshots; skipping the visual check"),
    (r"\[OJOS\] el modelo pidio ver mas: (.*)", r"[EYES] the model asked to see more: \1"),
    (r"\[OJOS\] parches visuales no aplicables \((\d+) fallos\); se conserva la version anterior", r"[EYES] visual patches don't apply (\1 failures); keeping the previous version"),
    (r"\[OJOS\] error interno(?: \(web\))?, se omite: (.*)", r"[EYES] internal error, skipped: \1"),
    # --- edicion
    (r"\[EDICION\] la pagina usa el kit: el modelo ve (\d+) car\. en vez de (\d+) \(el kit se vuelve a poner al guardar\)", r"[EDIT] the page uses the kit: the model sees \1 chars instead of \2 (the kit is put back when saving)"),
    (r"\[EDICION\] el modo parches no funciono; se usa el modo archivo completo", r"[EDIT] patch mode didn't work; using whole-file mode"),
    (r"\[EDICION\] no quedo una version valida \((.*)\); se conserva el archivo original", r"[EDIT] no valid version came out (\1); keeping the original file"),
    (r"\[EDICION\] (.+?) editado con (\d+) parche\(s\) en (\d+) llamada\(s\); copia de seguridad en (.*)", r"[EDIT] \1 edited with \2 patch(es) in \3 call(s); backup in \4"),
    (r"\[EDICION\] (.+?) reescrito en (\d+) llamada\(s\); copia de seguridad en (.*)", r"[EDIT] \1 rewritten in \2 call(s); backup in \3"),
    (r"\[EDICION\] (\d+) bloque\(s\) no coincidieron con el archivo; 1 llamada corta para repetir solo esos", r"[EDIT] \1 block(s) didn't match the file; 1 short call to redo just those"),
    (r"\[EDICION\] la pagina da error al ejecutarse: (.*)", r"[EDIT] the page fails when run: \1"),
    (r"\[EDICION\] la 1a version no paso la revision \((.*)\); 1 llamada de correccion", r"[EDIT] the first version failed the check (\1); 1 fix call"),
    (r"\[EDICION\] la version con parches no paso la revision \((.*)\); 1 llamada corta de correccion", r"[EDIT] the patched version failed the check (\1); 1 short fix call"),
    (r"\[EDICION\] el archivo original ya daba error al ejecutarse; la edicion no lo empeora", r"[EDIT] the original file already failed when run; the edit doesn't make it worse"),
    # --- memoria, adjuntos, otros de la ventana
    (r"\[MEMORIA\] comprimiendo la conversación \(modelo local\)…", r"[MEMORY] compressing the conversation (local model)…"),
    (r"\[MEMORIA\] compresión OK \((.*)\)", r"[MEMORY] compression OK (\1)"),
    (r"\[MEMORIA\] compresión omitida: (.*)", r"[MEMORY] compression skipped: \1"),
    (r"Máximo (\d+) adjuntos por mensaje\.", r"At most \1 attachments per message."),
    (r"Adjunto largo '(.+?)': se envian (\d+) de (\d+) caracteres \(SOVNODE_ATTACH_MAX_CHARS\)", r"Long attachment '\1': sending \2 of \3 characters (SOVNODE_ATTACH_MAX_CHARS)"),
    (r"Modelo local: (.*)", r"Local model: \1"),
    (r"Modelo por tarea: (.*)", r"Model per task: \1"),
    (r"Bucle de herramientas: '(.+?)' se repitió sin avanzar — abortando\.", r"Tool loop: '\1' repeated without progress — aborting."),
    (r"Blindaje de archivos: sintetizando write_file\('(.+?)'\) \((\d+) bytes de código\)\.", r"File guard: building write_file('\1') (\2 bytes of code)."),
    (r"Blindaje de archivos: sintetizando read_file\('(.+?)'\)\.", r"File guard: building read_file('\1')."),
    (r"Blindaje de archivos: sin nombre de archivo — sintetizando list_dir\('\.'\)\.", r"File guard: no file name — building list_dir('.')."),
    (r"Blindaje de archivos: 'modificar (.+?)' ya se leyó en este turno — generando el cambio directamente sobre el contenido real en vez de releerlo de nuevo\.", r"File guard: 'modify \1' was already read this turn — making the change directly on the real content instead of reading it again."),
    (r"Blindaje de archivos: 'modificar (.+?)' — leyendo el archivo actual primero \(evita reemplazarlo por un stub\)\.", r"File guard: 'modify \1' — reading the current file first (avoids replacing it with a stub)."),
    (r"Blindaje de archivos: pregunta sobre '(.+?)' respondida con texto — no se regenera\.", r"File guard: question about '\1' answered with text — not regenerated."),
    (r"Blindaje de archivos: se rescató el código completo pegado en prosa para `(.+?)` en vez de descartar el write_file de stub\.", r"File guard: rescued the full code pasted in prose for `\1` instead of discarding the stub write_file."),
    (r"Blindaje de archivos: se descartó un write_file de stub sobre `(.+?)` en el bucle de herramientas\.", r"File guard: discarded a stub write_file over `\1` in the tool loop."),
    (r"Blindaje de archivos: el modelo (.*?) — regenerando el contenido con (.+?) \((.*)", r"File guard: the model \1 — regenerating the content with \2 (\3"),
    (r"Blindaje de archivos: (.*)", r"File guard: \1"),
    (r"\[ANADIDOR\] contexto de (\d+) caracteres; el modelo escribe solo el codigo nuevo", r"[ADDER] context of \1 chars; the model writes only the new code"),
    (r"\[ANADIDOR\] (\d+) funcion\(es\) nueva\(s\) verificadas: (.*?) \(antes de la linea (\d+)\)", r"[ADDER] \1 new function(s) verified: \2 (before line \3)"),
    (r"\[ANADIDOR\] el codigo nuevo no se pudo verificar \(sintaxis, nombres repetidos o ancla\); camino normal", r"[ADDER] the new code couldn't be verified (syntax, repeated names or anchor); normal path"),
    (r"\[LECTOR\] (.+?) leido por Python \((\d+) caracteres de resumen(.*?)\); una sola llamada al modelo(.*)", r"[READER] \1 read by Python (\2 chars of summary\3); a single model call\4"),
    (r"\[RESUMEN\] '(.+?)': (\d+) car\. en total(.*?) -> datos utiles de (\d+) car\.; el modelo grande recibe esto en vez de (\d+) car\.", r"[SUMMARY] '\1': \2 chars in total\3 -> useful data of \4 chars; the big model gets this instead of \5 chars"),
    (r"\[EMPAQUETADOR\] trozos elegidos por Python: (.*)", r"[PACKER] chunks picked by Python: \1"),
    (r"\[TIPOGRAFO\] archivo: (.+?) \((\d+) lineas, (\d+) funciones\)", r"[LAYOUT] file: \1 (\2 lines, \3 functions)"),
    (r"\[TIPOGRAFO\] (.+?) no tiene funciones o no es Python valido; camino normal", r"[LAYOUT] \1 has no functions or isn't valid Python; normal path"),
    (r"\[TIPOGRAFO\] no se encontraron trozos relevantes; aviso al usuario \(sin ruta normal\)", r"[LAYOUT] no relevant chunks found; telling the user (no normal path)"),
    (r"\[TIPOGRAFO\] no se pudo aplicar: (.*?) \(respuesta guardada en (.+?)\)", r"[LAYOUT] couldn't apply: \1 (reply saved in \2)"),
    (r"\[TIPOGRAFO\] cierre armado por Python con el cambio real -- se omite la llamada de cierre\.", r"[LAYOUT] closing written by Python with the real change -- the closing call is skipped."),
    (r"\[Claude\] parametro thinking rechazado por la API: (.*)", r"[Claude] thinking parameter rejected by the API: \1"),
    (r"\[MEDIDA\] (\d+) archivo\(s\) adicional\(es\) escrito\(s\) en la misma pasada \(el proyecto tenia varios archivos\)\.", r"[METRIC] \1 extra file(s) written in the same pass (the project had several files)."),
    (r"\[MEDIDA\] (\d+) lectura\(s\) adicional\(es\) ejecutada\(s\) en la misma pasada(.*)", r"[METRIC] \1 extra read(s) done in the same pass\2"),
    (r"\[ALARMA\] Pasada final forzada \((.*?)\) y NO se aplico ninguna edicion al archivo: el turno se cierra sin haber modificado nada, aunque el pie diga '(.*?)'\.", r"[ALERT] Forced final pass (\1) and NO edit was applied to the file: the turn ends without changing anything, even if the footer says '\2'."),
    (r"\(desconocidos, se dibuja uno generico: (.*?)\)", r"(unknown, a generic one is drawn: \1)"),
    (r"letra (\S+) propio del sistema", r"font \1 own system"),
    (r"\[MEMORIA\] compresión (\S+) \((.*)\)", r"[MEMORY] compression \1 (\2)"),
    (r"Circuit-breaker fast_path: la regeneración también falló — fallback seguro\.", r"Circuit-breaker fast_path: the regeneration also failed — safe fallback."),
    (r"Circuit-breaker fast_path: (.*?) — regenerando con prompt mínimo\.", r"Circuit-breaker fast_path: \1 — regenerating with a minimal prompt."),
    (r"Vision local: solo se analiza la primera imagen\.", r"Local vision: only the first image is analyzed."),
    (r"\(total sesión: ", r"(session total: "),
    (r"^Razonando respuesta\.\.\.$", r"Reasoning..."), (r"Turno completado", r"Turn completed"),
    # --- pasos del panel "Trabajo" (texto tecnico, por si no pasan por los pensamientos)
    (r"^Leyó un archivo$", r"Read a file"), (r"^Leyó (.+)$", r"Read \1"), (r"^Listó la carpeta$", r"Listed the folder"),
    (r"^Ejecutó un comando$", r"Ran a command"), (r"^Creó (.+)$", r"Created \1"), (r"^Editó (.+)$", r"Edited \1"),
    (r"^Llamada a (.+)$", r"Call to \1"), (r"^Lista de calidad: (.*)$", r"Checklist: \1"),
    (r"^Revisión automática: sin problemas$", r"Automatic check: no problems"), (r"^Revisión automática: (.*)$", r"Automatic check: \1"),
    (r"^Miró la captura: sin defectos visuales claros$", r"Looked at the screenshot: no clear visual defects"), (r"^Miró la captura: (.*)$", r"Looked at the screenshot: \1"),
    (r"^Una sola llamada al modelo; Python revisó el resultado$", r"A single model call; Python checked the result"),
]

# glosario de frases cortas (para lo que ninguna regla conoce); de la mas larga a la mas corta
# Solo frases enteras: cambiar palabras sueltas deja "Spanglish" ("el model escribe"), que se lee peor que el español.
GLOSARIO: List[Tuple[str, str]] = [
    ("camino normal", "normal path"), ("se conserva la version anterior", "keeping the previous version"),
    ("se conserva el archivo original", "keeping the original file"), ("llamada(s) al modelo", "model call(s)"),
    ("errores sin resolver", "unresolved errors"), ("copia de seguridad", "backup"), (" caracteres)", " chars)"), (" car.", " chars"),
]

_COMP = [(re.compile(a), b) for a, b in REGLAS]
_ETQ = re.compile(r"\[(" + "|".join(sorted((re.escape(k) for k in ETIQUETAS), key=len, reverse=True)) + r")\]")
_ES = re.compile(r"[áéíóúñ¿¡]|\b(de|del|la|las|los|el|que|sin|con|para|por|una|se|esta|tras|cuando|hay|solo|lista|llamada|guia|añadid\w*|escrib\w*|revis\w*|"
                 r"pedido|archivo|carpeta|modelo|errores|corregid\w*|aviso|turno|camino|nuevo|nueva|ejemplo|pasada|todavia|tambien)\b", re.I)


def tiene_espanol(t: str) -> bool:
    return bool(_ES.search(t or ""))


def traducir(texto: str) -> str:
    """Español -> ingles para MOSTRAR (solo si la interfaz esta en ingles). Linea por linea; lo desconocido queda igual."""
    if not _INGLES or not texto:
        return texto
    try:
        return "\n".join(_linea(l) for l in str(texto).split("\n"))
    except Exception:
        return texto


def traducir_log(texto: str) -> str:
    """Como traducir(), pero para la Terminal: traduce si el PEDIDO esta en ingles (aunque la interfaz este en español)."""
    global _INGLES
    if not texto or not ingles_log():
        return texto
    viejo, _INGLES = _INGLES, True
    try:
        return traducir(texto)
    finally:
        _INGLES = viejo


def _linea(t: str) -> str:
    if not t.strip():
        return t
    usadas = 0
    for rx, rep in _COMP:   # una linea puede tener varias frases conocidas ("corregido: ejemplo: se quitaron...")
        if rx.search(t):
            t = rx.sub(rep, t, count=1)
            usadas += 1
            if usadas >= 3:
                break
    t = re.sub(r"(read the request as: )CREAR\b", r"\1CREATE", t)
    t = re.sub(r"(read the request as: )EDITAR\b", r"\1EDIT", t)
    t = re.sub(r"(read the request as: )PREGUNTA\b", r"\1QUESTION", t)
    t = t.replace(" car.]", " chars]")
    t = _ETQ.sub(lambda m: "[" + ETIQUETAS[m.group(1)] + "]", t)
    if tiene_espanol(t):
        for es, en in GLOSARIO:
            t = t.replace(es, en)
    return t


def cobertura(lineas: Iterable[str]) -> Tuple[int, int, List[str]]:
    """(lineas con español antes, lineas con español despues, ejemplos que quedan). Para medir que falta."""
    global _INGLES
    viejo, _INGLES = _INGLES, True
    antes = despues = 0
    quedan: List[str] = []
    try:
        for l in lineas:
            if tiene_espanol(l):
                antes += 1
                r = traducir(l)
                if tiene_espanol(r):
                    despues += 1
                    quedan.append(r)
    finally:
        _INGLES = viejo
    return antes, despues, quedan
