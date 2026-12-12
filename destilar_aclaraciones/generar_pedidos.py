"""Genera pedidos NUEVOS (no estan en los 77 de bench_aclaraciones.py) para que Haiku los etiquete.
Solo se guardan los que pasan el filtro gratis de SovNode (aclaraciones.vale_llamar): son los unicos que hoy llegan al modelo.
Uso:  python generar_pedidos.py   -> escribe pedidos_nuevos.txt (uno por linea). Sin red, sin costo."""
import os, sys, random
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI)); sys.path.insert(0, os.path.join(os.path.dirname(AQUI), "benchmarks")); sys.path.insert(0, os.path.join(os.path.dirname(AQUI), "src", "core"))
import aclaraciones as A
import bench_aclaraciones as B

random.seed(7)
VERBOS = ["crea", "hazme", "haz", "quiero", "necesito", "programa", "genera", "construye", "arma", "disena"]
VERBOS_EN = ["create", "make me", "build", "I want", "generate", "code"]
JUEGOS = ["un juego de naves", "un juego de memoria", "un juego de damas", "un juego de tenis", "un juego de futbol", "un juego de zombies",
          "un arkanoid", "un space invaders", "un juego de trivia", "un juego de dados", "un juego de carros", "un juego de pesca",
          "un juego de tanques", "un juego de laberinto", "un juego de cartas uno", "un juego de golf", "un juego de bolos", "un runner infinito"]
JUEGOS_EN = ["a space shooter game", "a memory card game", "a checkers game", "a breakout game", "a trivia game", "a racing game", "a fishing game", "a tower defense game"]
WEBS = ["una pagina para mi barberia", "una pagina para un gimnasio", "una landing para una app de finanzas", "una pagina de una veterinaria",
        "un sitio para una panaderia", "una pagina para un dentista", "una pagina de bienes raices", "una pagina para mi banda de rock",
        "una pagina de un hotel en la playa", "una tienda de zapatos", "una pagina para una agencia de viajes", "una pagina de un taller mecanico",
        "un portafolio de fotografo", "una pagina para una escuela de idiomas", "una landing de un curso online", "una pagina de una floristeria"]
WEBS_EN = ["a website for my bakery", "a landing page for a gym", "a portfolio for a photographer", "an online store for sneakers", "a page for a dental clinic", "a hotel website"]
APPS = ["una app de notas", "un gestor de contrasenas", "un conversor de monedas", "un cronometro", "una app de habitos", "un generador de contrasenas",
        "un lector de csv", "una agenda de contactos", "un inventario para mi tienda", "una app de presupuesto", "un traductor de unidades", "una calculadora de imc"]
APPS_EN = ["a notes app", "a password generator", "a currency converter", "a habit tracker", "an expense tracker", "a pomodoro timer"]
VISUALES = ["una pagina con un dragon en 3d", "una animacion de olas en canvas", "un cubo de rubik 3d que gire", "una pagina con fuegos artificiales",
            "una simulacion de gravedad con pelotas", "una pagina con un gato 3d", "una animacion de estrellas fugaces", "un modelo 3d de un avion",
            "una pagina con un reloj digital animado", "una simulacion de un pendulo doble", "un auto 3d realista en una pagina"]
VISUALES_EN = ["a 3d dragon page", "a canvas wave animation", "a spinning rubik cube in 3d", "a fireworks page", "a realistic 3d car"]
DET = {
 "juego": ["con pygame, 2 jugadores en el mismo teclado, puntaje y pantalla de game over", "en html, estilo pixel art, contra la computadora, con 3 niveles",
           "para un jugador, con vidas, puntaje alto guardado y sonidos", "en una pagina web, controles con flechas, dificultad que sube con el tiempo"],
 "juego_en": ["in pygame, 2 players on one keyboard, score and game over screen", "single player in the browser, arrow keys, 3 levels and a high score"],
 "web": ["oscura y moderna, con menu, galeria, precios y formulario de contacto", "en una sola pagina, colores pastel, secciones de servicios, horarios y mapa",
         "estilo minimalista, con modo oscuro, testimonios de ejemplo y boton de whatsapp", "con carrito, filtros por categoria y pagina de producto"],
 "web_en": ["dark modern style with menu, gallery, pricing and contact form", "one page, pastel colors, services, opening hours and map"],
 "app": ["con tkinter, tema claro, guardar en json y busqueda", "para consola, con menu de opciones y validacion de datos", "como pagina web, guarda en el navegador y exporta a csv"],
 "app_en": ["with tkinter, light theme, saves to json and has search", "as a web page that saves in the browser and exports to csv"],
 "visual": ["que se pueda girar con el mouse y con buena iluminacion", "a pantalla completa, colores neon y que se mueva sola"],
 "visual_en": ["that you can rotate with the mouse, nice lighting", "fullscreen with neon colors"],
}
GRUPOS = [(JUEGOS, "juego"), (JUEGOS_EN, "juego_en"), (WEBS, "web"), (WEBS_EN, "web_en"), (APPS, "app"), (APPS_EN, "app_en"), (VISUALES, "visual"), (VISUALES_EN, "visual_en")]

pedidos = set()
for cosas, cat in GRUPOS:
    en = cat.endswith("_en")
    verbos = VERBOS_EN if en else VERBOS
    for cosa in cosas:
        for v in random.sample(verbos, 2):
            pedidos.add(f"{v} {cosa}")                                  # corto y vago
        for d in random.sample(DET[cat], min(2, len(DET[cat]))):
            pedidos.add(f"{random.choice(verbos)} {cosa} {d}")           # detallado
        if random.random() < 0.3:
            pedidos.add(f"{random.choice(verbos)} {cosa} {'please' if en else 'porfa'}")

oro = {t.strip().lower() for t, _ in B.CASOS}
final = sorted(p for p in pedidos if p.lower() not in oro and A.vale_llamar(p))
with open(os.path.join(AQUI, "pedidos_nuevos.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(final) + "\n")
print(f"{len(final)} pedidos nuevos (de {len(pedidos)} generados; el resto no pasa el filtro gratis o ya estaba en los 77)")
