import pygame

pygame.init()
screen = pygame.display.set_mode((640, 480))
clock = pygame.time.Clock()
nave_x, nave_y = 320, 400
velocidad = 5
teclas = pygame.key.get_pressed()

running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
    if teclas[pygame.K_LEFT]:
        nave_x -= velocidad
    if teclas[pygame.K_RIGHT]:
        nave_x += velocidad
    screen.fill((10, 10, 30))
    pygame.draw.polygon(screen, (0, 200, 255), [(nave_x, nave_y - 20), (nave_x - 15, nave_y + 15), (nave_x + 15, nave_y + 15)])
    pygame.display.flip()
    clock.tick(60)
pygame.quit()
