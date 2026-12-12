import math
import random
import pygame

W, H = 800, 600
WORLD = 2000
SEG = 8
pygame.init()
screen = pygame.display.set_mode((W, H))
pygame.display.set_caption("Slither")
clock = pygame.time.Clock()
font = pygame.font.SysFont(None, 28)


class Snake:
    def __init__(self, x, y, color, bot=False):
        self.color = color
        self.bot = bot
        self.body = [[x - i * SEG, y] for i in range(10)]
        self.dir = random.uniform(0, 2 * math.pi)
        self.alive = True

    def head(self):
        return self.body[0]

    def move(self, target):
        hx, hy = self.head()
        if target is None:
            return
        ang = math.atan2(target[1] - hy, target[0] - hx)
        diff = (ang - self.dir + math.pi) % (2 * math.pi) - math.pi
        self.dir += max(-0.12, min(0.12, diff))
        speed = 1.5
        nx = hx + math.cos(self.dir) * speed
        ny = hy + math.sin(self.dir) * speed
        self.body.insert(0, [nx, ny])
        if len(self.body) > self.length:
            self.body.pop()

    length = 10


def random_food():
    return [random.uniform(0, WORLD), random.uniform(0, WORLD)]


player = Snake(WORLD / 2, WORLD / 2, (80, 220, 80))
player.length = 10
bots = [Snake(random.uniform(0, WORLD), random.uniform(0, WORLD), (220, 80, 80), True) for _ in range(5)]
for b in bots:
    b.length = 10
foods = [random_food() for _ in range(250)]
best = 10
running = True
while running:
    for e in pygame.event.get():
        if e.type == pygame.QUIT:
            running = False

    mx, my = pygame.mouse.get_pos()
    target = [player.head()[0] + mx - W / 2, player.head()[1] + my - H / 2]
    player.move(target)

    for b in bots:
        if not b.alive:
            continue
        near = min(foods, key=lambda f: (f[0] - b.head()[0]) ** 2 + (f[1] - b.head()[1]) ** 2)
        b.move(near)
        b.body[0][0] = max(0, min(WORLD, b.body[0][0]))
        b.body[0][1] = max(0, min(WORLD, b.body[0][1]))

    for s in [player] + bots:
        s.body[0][0] = max(0, min(WORLD, s.body[0][0]))
        s.body[0][1] = max(0, min(WORLD, s.body[0][1]))
        hx, hy = s.head()
        for f in foods[:]:
            if (f[0] - hx) ** 2 + (f[1] - hy) ** 2 < 100:
                foods.remove(f)
                foods.append(random_food())
                s.length += 3

    for s in [player] + bots:
        hx, hy = s.head()
        for other in [player] + bots:
            start = 1 if other is s else 0
            for seg in other.body[start:]:
                if (seg[0] - hx) ** 2 + (seg[1] - hy) ** 2 < 64:
                    if s is player:
                        player.alive = False
                    else:
                        s.alive = False
                    break

    if not player.alive:
        best = max(best, player.length)
        for seg in player.body[::2]:
            foods.append([seg[0], seg[1]])
        player = Snake(random.uniform(0, WORLD), random.uniform(0, WORLD), (80, 220, 80))
        player.length = 10

    cx = player.head()[0] - W / 2
    cy = player.head()[1] - H / 2
    screen.fill((20, 20, 30))
    for gx in range(int(-cx) % 50 - 50, W, 50):
        pygame.draw.line(screen, (35, 35, 50), (gx, 0), (gx, H))
    for gy in range(int(-cy) % 50 - 50, H, 50):
        pygame.draw.line(screen, (35, 35, 50), (0, gy), (W, gy))
    for f in foods:
        pygame.draw.circle(screen, (255, 220, 0), (int(f[0] - cx), int(f[1] - cy)), 4)
    for s in [player] + bots:
        for seg in s.body[:s.length]:
            pygame.draw.circle(screen, s.color, (int(seg[0] - cx), int(seg[1] - cy)), SEG)
    texto = font.render(f"Longitud: {player.length}   Mejor: {max(best, player.length)}   Bots vivos: {sum(b.alive for b in bots)}", True, (255, 255, 255))
    screen.blit(texto, (10, 10))
    pygame.display.flip()
    clock.tick(60)

pygame.quit()
