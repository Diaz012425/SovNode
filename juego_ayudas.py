"""Ayudas visuales listas para juegos pygame (las usa SovNode para que el modelo escriba solo la logica).
Todo es pygame puro, sin dependencias. Uso:
    from juego_ayudas import rect_contorno, circulo_contorno, texto, Particulas, Temblor
"""
import random
import pygame

OSCURO = (30, 30, 40)
_fuentes = {}


def _fuente(tam):
    if tam not in _fuentes:
        pygame.font.init()
        _fuentes[tam] = pygame.font.SysFont("arial", tam, bold=True)
    return _fuentes[tam]


def rect_contorno(sup, color, rect, grosor=3, radio=6, contorno=OSCURO):
    """Rectangulo redondeado con contorno oscuro grueso."""
    rect = pygame.Rect(rect)
    pygame.draw.rect(sup, contorno, rect, border_radius=radio)
    interior = rect.inflate(-2 * grosor, -2 * grosor)
    if interior.w > 0 and interior.h > 0:
        pygame.draw.rect(sup, color, interior, border_radius=max(0, radio - grosor // 2))


def circulo_contorno(sup, color, centro, radio, grosor=3, contorno=OSCURO):
    """Circulo con contorno oscuro grueso."""
    pygame.draw.circle(sup, contorno, (int(centro[0]), int(centro[1])), int(radio))
    if radio > grosor:
        pygame.draw.circle(sup, color, (int(centro[0]), int(centro[1])), int(radio - grosor))


def texto(sup, msg, pos, tam=24, color=(255, 255, 255), centrado=False, sombra=True):
    """Texto con sombra que se ENCOGE solo si no cabe, para que nunca se salga de la pantalla."""
    ancho_max = sup.get_width() - 12
    while tam > 10:
        img = _fuente(tam).render(str(msg), True, color)
        if img.get_width() <= ancho_max:
            break
        tam -= 2
    x, y = pos
    if centrado:
        x -= img.get_width() // 2
    x = max(6, min(x, sup.get_width() - img.get_width() - 6))
    if sombra:
        sup.blit(_fuente(tam).render(str(msg), True, OSCURO), (x + 2, y + 2))
    sup.blit(img, (x, y))


class Particulas:
    """Chispas simples: emitir() al golpear/saltar, actualizar() y dibujar() cada cuadro."""
    def __init__(self):
        self.lista = []

    def emitir(self, x, y, color=(255, 220, 80), n=12):
        for _ in range(n):
            self.lista.append([x, y, random.uniform(-3, 3), random.uniform(-4, 1), random.randint(14, 26), color])

    def actualizar(self):
        for p in self.lista:
            p[0] += p[2]
            p[1] += p[3]
            p[3] += 0.25
            p[4] -= 1
        self.lista = [p for p in self.lista if p[4] > 0]

    def dibujar(self, sup):
        for p in self.lista:
            pygame.draw.circle(sup, OSCURO, (int(p[0]), int(p[1])), 4)
            pygame.draw.circle(sup, p[5], (int(p[0]), int(p[1])), 3)


class Temblor:
    """Temblor corto de pantalla: sacudir() al golpe; offset() devuelve (dx, dy) que se suma al dibujar."""
    def __init__(self):
        self.frames = 0
        self.fuerza = 0

    def actualizar(self):
        """Compatibilidad: el modelo a veces la llama como a Particulas. El temblor se gasta en offset(), aqui no hace falta nada."""
        return None

    def sacudir(self, frames=8, fuerza=5):
        self.frames, self.fuerza = frames, fuerza

    def offset(self):
        if self.frames <= 0:
            return (0, 0)
        self.frames -= 1
        return (random.randint(-self.fuerza, self.fuerza), random.randint(-self.fuerza, self.fuerza))
