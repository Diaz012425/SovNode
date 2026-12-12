import pygame

pygame.init()
screen = pygame.display.set_mode((640, 480))
clock = pygame.time.Clock()
suelo = 400
jugador = pygame.Rect(100, suelo - 40, 30, 40)

running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
    teclas = pygame.key.get_pressed()
    if teclas[pygame.K_LEFT]:
        jugador.x -= 4
    if teclas[pygame.K_RIGHT]:
        jugador.x += 4
    screen.fill((100, 180, 255))
    pygame.draw.rect(screen, (60, 140, 60), (0, suelo, 640, 80))
    pygame.draw.rect(screen, (220, 40, 40), jugador)
    pygame.display.flip()
    clock.tick(60)
pygame.quit()
