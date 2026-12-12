import pygame

pygame.init()
screen = pygame.display.set_mode((640, 480))
clock = pygame.time.Clock()
nave_x, nave_y = 320, 400

running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
    screen.fill((10, 10, 30))
    pygame.draw.polygon(screen, (0, 200, 255), [(nave_x, nave_y - 20), (nave_x - 15, nave_y + 15), (nave_x + 15, nave_y + 15)])
    pygame.display.flip()
    clock.tick(60)
pygame.quit()
