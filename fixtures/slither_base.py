import math
import random
import pygame

pygame.init()
WIDTH, HEIGHT = 800, 600
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Slither")
clock = pygame.time.Clock()
font = pygame.font.SysFont(None, 28)


class Snake:
    def __init__(self, x, y, color):
        self.body = [(x, y)]
        self.length = 10
        self.color = color
        self.angle = 0.0
        self.speed = 3

    def move(self, target):
        hx, hy = self.body[0]
        self.angle = math.atan2(target[1] - hy, target[0] - hx)
        nx = hx + math.cos(self.angle) * self.speed
        ny = hy + math.sin(self.angle) * self.speed
        self.body.insert(0, (nx, ny))
        while len(self.body) > self.length:
            self.body.pop()

    def draw(self):
        for (x, y) in self.body:
            pygame.draw.circle(screen, self.color, (int(x), int(y)), 8)


player = Snake(400, 300, (50, 200, 50))
bots = [Snake(random.randint(50, 750), random.randint(50, 550), (200, 50, 50)) for _ in range(2)]
food = [(random.randint(10, 790), random.randint(10, 590)) for _ in range(40)]

running = True
while running:
    clock.tick(60)
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
    player.move(pygame.mouse.get_pos())
    for b in bots:
        if food:
            nearest = min(food, key=lambda f: (f[0] - b.body[0][0]) ** 2 + (f[1] - b.body[0][1]) ** 2)
            b.move(nearest)
    for snake in [player] + bots:
        hx, hy = snake.body[0]
        for f in food[:]:
            if (f[0] - hx) ** 2 + (f[1] - hy) ** 2 < 144:
                food.remove(f)
                snake.length += 2
                food.append((random.randint(10, 790), random.randint(10, 590)))
    screen.fill((20, 20, 30))
    for f in food:
        pygame.draw.circle(screen, (240, 220, 60), f, 4)
    player.draw()
    for b in bots:
        b.draw()
    pygame.display.flip()

pygame.quit()
