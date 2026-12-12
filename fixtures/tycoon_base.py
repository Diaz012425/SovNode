import pygame
import sys

pygame.init()
W, H = 800, 600
screen = pygame.display.set_mode((W, H))
pygame.display.set_caption("Tycoon")
clock = pygame.time.Clock()
font = pygame.font.SysFont("arial", 20)

money = 100
machines = []  # cada maquina: [x, y, nivel]
COST_BUY = 50
COST_UPGRADE = 80
income_timer = 0

BUY_BTN = pygame.Rect(20, 540, 160, 40)
UP_BTN = pygame.Rect(200, 540, 160, 40)
SELL_BTN = pygame.Rect(380, 540, 160, 40)
selected = None

def draw_btn(rect, text, color):
    pygame.draw.rect(screen, color, rect, border_radius=6)
    t = font.render(text, True, (255, 255, 255))
    screen.blit(t, t.get_rect(center=rect.center))

def draw_machine(x, y, lvl, sel):
    base = (255, 215, 0) if sel else (80, 160, 255)
    pygame.draw.rect(screen, base, (x, y, 50, 50), border_radius=6)
    t = font.render(str(lvl), True, (0, 0, 0))
    screen.blit(t, t.get_rect(center=(x + 25, y + 25)))

while True:
    dt = clock.tick(60)
    income_timer += dt
    if income_timer >= 1000:
        income_timer -= 1000
        for m in machines:
            money += 10 * m[2]

    for e in pygame.event.get():
        if e.type == pygame.QUIT:
            pygame.quit()
            sys.exit()
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            pos = e.pos
            if BUY_BTN.collidepoint(pos) and money >= COST_BUY:
                money -= COST_BUY
                machines.append([len(machines) * 60 % 740 + 30, 100 + (len(machines) // 12) * 60, 1])
            elif UP_BTN.collidepoint(pos) and selected is not None and money >= COST_UPGRADE:
                money -= COST_UPGRADE
                machines[selected][2] += 1
            elif SELL_BTN.collidepoint(pos) and selected is not None:
                money += 30 * machines[selected][2]
                machines.pop(selected)
                selected = None
            else:
                selected = None
                for i, m in enumerate(machines):
                    if pygame.Rect(m[0], m[1], 50, 50).collidepoint(pos):
                        selected = i
                        break

    screen.fill((30, 30, 40))
    for i, m in enumerate(machines):
        draw_machine(m[0], m[1], m[2], i == selected)

    screen.blit(font.render(f"Dinero: ${money}", True, (100, 255, 100)), (20, 20))
    screen.blit(font.render(f"Maquinas: {len(machines)}", True, (255, 255, 255)), (20, 50))

    draw_btn(BUY_BTN, f"Comprar ${COST_BUY}", (40, 150, 40))
    draw_btn(UP_BTN, f"Mejorar ${COST_UPGRADE}", (150, 120, 30))
    draw_btn(SELL_BTN, "Vender", (150, 40, 40))

    pygame.display.flip()
