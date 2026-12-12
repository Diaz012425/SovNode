import random
import pygame

W, H = 800, 400
PADDLE_W, PADDLE_H = 12, 80
pygame.init()
screen = pygame.display.set_mode((W, H))
pygame.display.set_caption("Pong")
clock = pygame.time.Clock()
font = pygame.font.SysFont(None, 36)

left_y = H / 2
right_y = H / 2
ball = {"x": W / 2, "y": H / 2, "vx": 5.0, "vy": 3.0}
score = [0, 0]


def reset_ball(direction):
    ball["x"], ball["y"] = W / 2, H / 2
    ball["vx"] = 5.0 * direction
    ball["vy"] = random.choice([-3.0, -2.0, 2.0, 3.0])


running = True
while running:
    for e in pygame.event.get():
        if e.type == pygame.QUIT:
            running = False

    # modo demo: las dos paletas siguen a la pelota
    left_y += max(-6, min(6, ball["y"] - left_y))
    right_y += max(-6, min(6, ball["y"] - right_y))

    ball["x"] += ball["vx"]
    ball["y"] += ball["vy"]
    if ball["y"] < 0 or ball["y"] > H:
        ball["vy"] = -ball["vy"]

    if ball["x"] <= 30 + PADDLE_W and abs(ball["y"] - left_y) < PADDLE_H / 2:
        ball["vx"] = abs(ball["vx"])
    if ball["x"] >= W - 30 - PADDLE_W and abs(ball["x"] - right_y) < PADDLE_H / 2:
        ball["vx"] = -abs(ball["vx"])

    if ball["x"] < 0:
        score[1] += 1
        reset_ball(1)
    if ball["x"] > W:
        score[0] += 1
        reset_ball(-1)

    screen.fill((10, 10, 10))
    pygame.draw.rect(screen, (230, 230, 230), (30, left_y - PADDLE_H / 2, PADDLE_W, PADDLE_H))
    pygame.draw.rect(screen, (230, 230, 230), (W - 30 - PADDLE_W, right_y - PADDLE_H / 2, PADDLE_W, PADDLE_H))
    pygame.draw.circle(screen, (255, 255, 255), (int(ball["x"]), int(ball["y"])), 8)
    screen.blit(font.render("%d - %d" % (score[0], score[1]), True, (255, 255, 255)), (W / 2 - 30, 10))
    pygame.display.flip()
    clock.tick(60)

pygame.quit()
