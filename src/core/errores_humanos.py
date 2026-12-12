# -*- coding: utf-8 -*-
"""errores_humanos.py -- Convierte los errores tecnicos ("[ERROR] Claude API devolvio HTTP 429: ...") en mensajes claros: que paso y que hacer (3-dic-2026).
Solo cambia lo que se MUESTRA en la burbuja de error. El texto interno "[ERROR]..." no se toca (el orquestador lo usa en ~90 comparaciones).
El detalle tecnico se conserva al final, para quien quiera copiarlo. Nunca lanza: ante cualquier duda devuelve el texto original."""
import re

_RULES = [
    # (patron sobre el texto en minusculas, (es, en))
    (r"tope de costo", None),  # ya viene explicado: se deja igual
    (r"http 401|http 403|invalid x-api-key|authentication|api key not valid|permission_denied|unauthorized",
     ("Tu clave de API no fue aceptada. Revisa que este bien pegada en Ajustes (sin espacios) y que siga activa en el sitio del proveedor.",
      "Your API key was not accepted. Check it is pasted correctly in Settings (no spaces) and still active with the provider.")),
    (r"credit balance|billing|insufficient|quota|http 402",
     ("Tu cuenta no tiene saldo o llego a su limite de uso. Agrega saldo en el sitio del proveedor y vuelve a intentar. No se perdio nada de tu proyecto.",
      "Your account is out of credit or hit its usage limit. Add credit with the provider and try again. Nothing in your project was lost.")),
    (r"http 429|rate.?limit|resource_exhausted|too many requests",
     ("Hiciste muchas peticiones seguidas y el servicio pidio esperar. Espera uno o dos minutos y vuelve a intentar.",
      "Too many requests in a row; the service asked you to wait. Wait a minute or two and try again.")),
    (r"http 413|prompt is too long|too long|context length|maximum context|too many tokens",
     ("El pedido o el proyecto es demasiado grande para una sola peticion. Prueba pidiendo el cambio sobre un archivo concreto, o con un pedido mas corto.",
      "The request or project is too large for one call. Try asking about one specific file, or a shorter request.")),
    (r"http 5\d\d|http 529|overloaded|unavailable|internal server error|bad gateway",
     ("El servicio esta saturado o fallando en este momento (no es culpa tuya). Intenta de nuevo en un momento; tu proyecto sigue igual.",
      "The service is busy or failing right now (not your fault). Try again in a moment; your project is unchanged.")),
    (r"ollama",
     ("No pude hablar con Ollama. Revisa que este abierto y que el modelo este descargado.",
      "I could not reach Ollama. Check it is running and the model is downloaded.")),
    (r"timed? ?out|timeout|read timed",
     ("La respuesta tardo demasiado y se corto. Intenta de nuevo; si pasa seguido, prueba con un pedido mas corto.",
      "The reply took too long and was cut off. Try again; if it keeps happening, try a shorter request.")),
    (r"connection|connect|getaddrinfo|name resolution|network|ssl|conexion|conexión",
     ("No pude conectarme a internet o al servicio. Revisa tu conexion y vuelve a intentar.",
      "I could not connect to the internet or the service. Check your connection and try again.")),
    (r"http 400|invalid_request|bad request",
     ("El servicio no acepto esa peticion. Suele arreglarse repitiendo el pedido con otras palabras o con menos texto adjunto.",
      "The service did not accept that request. Rewording it or attaching less usually fixes it.")),
    (r"imagen adjunta|attached image",
     ("No pude leer la imagen que adjuntaste. Prueba con otra imagen (PNG o JPG) o sin imagen.",
      "I could not read the image you attached. Try another one (PNG or JPG) or none.")),
]


def humanizar(texto: str, ingles: bool = False) -> str:
    try:
        t = str(texto or "")
        base = re.sub(r"^\s*\[ERROR(?: STREAMING)?\]?:?\s*", "", t).strip()
        low = base.lower()
        for pat, msg in _RULES:
            if re.search(pat, low):
                if msg is None:
                    return base
                tit = msg[1] if ingles else msg[0]
                return tit + ("\n\nTechnical detail: " if ingles else "\n\nDetalle tecnico: ") + base[:300]
        return (("Something went wrong. Try again; if it repeats, copy this detail.\n\nTechnical detail: " if ingles else
                 "Algo salio mal. Intenta de nuevo; si se repite, copia este detalle.\n\nDetalle tecnico: ") + base[:300]) if base else t
    except Exception:
        return str(texto or "")
