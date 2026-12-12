import pygame
import sys
import math

pygame.init()
WIDTH, HEIGHT = 800, 600
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Super Mario")
clock = pygame.time.Clock()


def _build_fx_overlay():
    # Viñeta suave en los bordes + brillo cálido arriba a la derecha (sol)
    import math

    def smooth_step(t: float) -> float:
     return t * t * (3.0 - 2.0 * t)

    surf = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    for i in range(WIDTH // 2):
     radius = max(i, WIDTH - 1 - i)
     intensity = smooth_step(radius / (WIDTH / 2)) * 80
     blue = max(0, min(255, int(50 + (radius / (WIDTH / 2)) * 10)))
     gray = max(0, min(255, int(intensity)))
     color = (gray, gray, blue, gray)
     pygame.draw.rect(surf, color, (i, i, WIDTH - 2 * i, HEIGHT - 2 * i), 1)
    glow_radius = 70
    glow_intensity = smooth_step(1 - glow_radius / 150) * 28
    glow_color = (255, 240, 170, int(glow_intensity))
    pygame.draw.circle(surf, glow_color, (glow_radius, glow_radius), glow_radius)
    return surf


_fx_overlay = _build_fx_overlay()
_orig_flip = pygame.display.flip
_orig_update = pygame.display.update


def _flip_with_fx():
    screen.blit(_fx_overlay, (0, 0))
    _orig_flip()


def _update_with_fx(*args, **kwargs):
    screen.blit(_fx_overlay, (0, 0))
    _orig_update(*args, **kwargs)


pygame.display.flip = _flip_with_fx
pygame.display.update = _update_with_fx

SKY_TOP = (50, 105, 235)
SKY_BOTTOM = (185, 225, 255)
HILL_DARK = (40, 145, 70)
HILL_LIGHT = (65, 180, 90)
GROUND_BROWN = (172, 84, 32)
GROUND_DARK = (112, 52, 18)
GRASS_GREEN = (52, 200, 90)
GRASS_LIGHT = (140, 240, 130)
BLOCK_GOLD = (248, 184, 60)
BLOCK_SHADOW = (185, 110, 20)
PIPE_GREEN = (20, 185, 40)
PIPE_LIGHT = (110, 235, 110)
PIPE_DARK = (10, 115, 25)
MARIO_RED = (228, 20, 60)
MARIO_BLUE = (25, 90, 210)
MARIO_SKIN = (254, 198, 158)
MARIO_SHOE = (110, 48, 12)
GOOMBA_BROWN = (168, 68, 24)
GOOMBA_DARK = (105, 38, 12)
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
FLAG_YELLOW = (252, 220, 80)

LEVEL_WIDTH = 3000
camera_x = 0
score = 0
lives = 3
game_over = False
hit_blocks = set()
popups = []
mushrooms = []
block_bumps = {}
coyote_timer = 0
jump_buffer = 0
anim_tick = 0
particles = []
combo = 0
combo_timer = 0


def spawn_burst(x, y, color, n=10):
    import random
    for _ in range(n):
        particles.append({"x": x, "y": y, "vx": random.uniform(-3, 3), "vy": random.uniform(-5, -1),
                          "life": random.randint(18, 30), "color": color})

mario_rect = pygame.Rect(100, 400, 30, 40)
mario_vx = 0
mario_vy = 0
on_ground = False
facing_right = True

platforms = []
for i in range(0, 3000, 40):
    if not (1200 <= i <= 1360 or 2000 <= i <= 2120):
        platforms.append(pygame.Rect(i, 520, 40, 80))

blocks = [
    pygame.Rect(300, 380, 40, 40),
    pygame.Rect(380, 380, 40, 40),
    pygame.Rect(420, 380, 40, 40),
    pygame.Rect(400, 260, 40, 40),
    pygame.Rect(700, 380, 40, 40),
    pygame.Rect(740, 380, 40, 40),
    pygame.Rect(1000, 380, 40, 40),
    pygame.Rect(1040, 260, 40, 40),
    pygame.Rect(1500, 380, 40, 40),
    pygame.Rect(1540, 380, 40, 40),
    # Zona nueva: bloques elevados, escalones sobre el foso y escalera final
    pygame.Rect(1800, 380, 40, 40),
    pygame.Rect(1840, 380, 40, 40),
    pygame.Rect(1880, 380, 40, 40),
    pygame.Rect(1840, 260, 40, 40),
    pygame.Rect(1240, 420, 40, 40),
    pygame.Rect(1300, 420, 40, 40),
    pygame.Rect(1400, 300, 40, 40),
]

# Escalera final antes de la bandera
for _col in range(4):
    for _row in range(_col + 1):
        blocks.append(pygame.Rect(2260 + _col * 40, 480 - _row * 40, 40, 40))

pipes = [
    pygame.Rect(500, 440, 60, 80),
    pygame.Rect(850, 400, 60, 120),
    pygame.Rect(1100, 360, 60, 160),
    pygame.Rect(1700, 440, 60, 80),
    pygame.Rect(2160, 400, 60, 120),
]

flag_rect = pygame.Rect(2500, 200, 10, 320)
flag_base = pygame.Rect(2485, 500, 40, 20)

ENEMY_SPAWNS = [(450, 490), (950, 490), (1600, 490), (800, 490), (1450, 490), (1900, 490), (2000 - 120, 490)]
enemies = [
    {"rect": pygame.Rect(x, y, 30, 30), "vx": -2, "vy": 0, "alive": True}
    for (x, y) in ENEMY_SPAWNS
]

COIN_POSITIONS = [
    (385, 340), (425, 340), (705, 340), (745, 340),
    (405, 220), (1045, 220),
    (600, 490), (640, 490), (680, 490),
    (1220, 380), (1260, 350), (1300, 350), (1340, 380),
    (1405, 260), (1425, 260),
    (1505, 340), (1545, 340),
    (1805, 340), (1845, 340), (1885, 340), (1845, 220),
    (2020, 400), (2050, 370), (2080, 370), (2105, 400),
    (2270, 440), (2390, 320),
    (950, 180), (975, 180), (1000, 180),
    (1950, 200), (1975, 200), (2000, 200),
    (1420, 260), (1450, 260), (1480, 260),
]


def make_coins():
    return [pygame.Rect(x, y, 20, 20) for (x, y) in COIN_POSITIONS]


coins = make_coins()

font = pygame.font.SysFont(None, 36)
popup_font = pygame.font.SysFont(None, 24)
all_obstacles = platforms + blocks + pipes

def add_popup(x, y, text):
    popups.append({"x": x, "y": y, "text": text, "timer": 40})

def spawn_mushroom(b):
    # Sale desde dentro del bloque: arranca oculto y emerge hacia arriba
    mushrooms.append({"rect": pygame.Rect(b.x + 5, b.bottom - 30, 30, 30), "vx": 0, "vy": 0,
                      "emerge": 0, "target_y": b.top - 30, "alive": True, "block": b.copy()})


def reset_game(full_reset=False):
    global mario_rect, mario_vx, mario_vy, camera_x, score, coins, lives, game_over, won, on_ground, facing_right, coyote_timer, jump_buffer
    if full_reset:
        lives = 3
        score = 0
        game_over = False
        won = False
        hit_blocks.clear()
        if current_level != 0:
            load_level(0)
    mario_rect.x = 100
    mario_rect.y = 400
    mario_vx = 0
    mario_vy = 0
    on_ground = False
    facing_right = True
    coyote_timer = 0
    jump_buffer = 0
    camera_x = 0
    popups.clear()
    mushrooms.clear()
    block_bumps.clear()
    global combo, combo_timer
    combo = 0
    combo_timer = 0
    for e, spawn in zip(enemies, ENEMY_SPAWNS):
        e["rect"].topleft = spawn
    for e in enemies:
        e["alive"] = True
        e["vx"] = -2
        e["vy"] = 0
    coins = make_coins()

def player_death():
    global lives, game_over
    lives -= 1
    if lives <= 0:
        game_over = True
    else:
        reset_game(full_reset=False)

# ---- Sistema de niveles ----
def _auto_coins(bl, extra=()):
    return [(x + 10, y - 40) for (x, y) in bl] + [(x, 490) for x in extra]


_L2_BLOCKS = [(300, 380), (340, 380), (380, 380), (380, 260), (900, 380), (940, 380), (940, 260),
              (1440, 420), (1500, 420), (1700, 380), (1740, 380), (1780, 380), (1740, 260),
              (2320, 420), (2380, 420)]
_L3_BLOCKS = [(300, 380), (340, 380), (380, 260), (540, 420), (580, 420), (800, 380), (840, 380),
              (880, 380), (840, 260), (1040, 420), (1080, 420), (1540, 420), (1600, 420),
              (2060, 420), (2640, 420), (2700, 420)]

LEVELS = [
    {  # Nivel 1: el original
        "width": 3000, "gaps": [(1200, 1360), (2000, 2120)],
        "blocks": [(b.x, b.y) for b in blocks], "stairs": None,
        "pipes": [(p.x, p.height) for p in pipes], "flag": 2500,
        "enemies": [x for (x, _y) in ENEMY_SPAWNS], "coins": list(COIN_POSITIONS),
    },
    {  # Nivel 2
        "width": 3400, "gaps": [(600, 680), (1400, 1520), (2300, 2420)],
        "blocks": _L2_BLOCKS, "stairs": (2900, 5),
        "pipes": [(1100, 80), (1250, 120), (2000, 120)], "flag": 3250,
        "enemies": [450, 800, 1000, 1330, 1650, 1900, 2100, 2600],
        "coins": _auto_coins(_L2_BLOCKS, (200, 240, 900)),
    },
    {  # Nivel 3
        "width": 3800, "gaps": [(500, 620), (1000, 1120), (1500, 1620), (2000, 2120), (2600, 2720)],
        "blocks": _L3_BLOCKS, "stairs": (3200, 6),
        "pipes": [(700, 80), (1250, 120), (1800, 120), (2300, 80), (2400, 120)], "flag": 3600,
        "enemies": [400, 780, 900, 1320, 1400, 1750, 1900, 2250, 2480, 2900, 3000],
        "coins": _auto_coins(_L3_BLOCKS, (200, 240, 1300)),
    },
]
current_level = 0


def load_level(idx):
    global LEVEL_WIDTH, ENEMY_SPAWNS, COIN_POSITIONS, current_level
    current_level = idx
    L = LEVELS[idx]
    LEVEL_WIDTH = L["width"]
    platforms[:] = [pygame.Rect(i, 520, 40, 80) for i in range(0, LEVEL_WIDTH, 40)
                    if not any(a <= i <= b for (a, b) in L["gaps"])]
    blocks[:] = [pygame.Rect(x, y, 40, 40) for (x, y) in L["blocks"]]
    if L["stairs"]:
        sx, n = L["stairs"]
        for col in range(n):
            for row in range(col + 1):
                blocks.append(pygame.Rect(sx + col * 40, 480 - row * 40, 40, 40))
    pipes[:] = [pygame.Rect(x, 520 - h, 60, h) for (x, h) in L["pipes"]]
    all_obstacles[:] = platforms + blocks + pipes
    flag_rect.x = L["flag"]
    flag_base.x = L["flag"] - 15
    ENEMY_SPAWNS = [(x, 490) for x in L["enemies"]]
    enemies[:] = [{"rect": pygame.Rect(x, y, 30, 30), "vx": -2, "vy": 0, "alive": True}
                  for (x, y) in ENEMY_SPAWNS]
    COIN_POSITIONS = L["coins"]
    hit_blocks.clear()
    mushrooms.clear()
    block_bumps.clear()
    pygame.display.set_caption("Super Mario - Nivel %d/%d" % (idx + 1, len(LEVELS)))


running = True
won = False

while running:
    clock.tick(60)
    anim_tick += 1
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_r:
                reset_game(full_reset=True)
                won = False
            if not (game_over or won) and event.key in (pygame.K_SPACE, pygame.K_UP, pygame.K_w):
                jump_buffer = 8
        elif event.type == pygame.KEYUP:
            if event.key in (pygame.K_SPACE, pygame.K_UP, pygame.K_w) and mario_vy < -6:
                mario_vy = -6

    if won and current_level < len(LEVELS) - 1:
        load_level(current_level + 1)
        reset_game(full_reset=False)
        won = False

    if not (game_over or won):
        if jump_buffer > 0:
            jump_buffer -= 1
        if jump_buffer > 0 and (on_ground or coyote_timer > 0):
            mario_vy = -15.5
            on_ground = False
            coyote_timer = 0
            jump_buffer = 0

        keys = pygame.key.get_pressed()
        speed = 8 if (keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT]) else 5
        mario_vx = 0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            mario_vx -= speed
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            mario_vx += speed
        if mario_vx > 0:
            facing_right = True
        elif mario_vx < 0:
            facing_right = False

        mario_vy = min(13, mario_vy + 0.75)

        mario_rect.x += int(mario_vx)
        mario_rect.x = max(0, min(mario_rect.x, LEVEL_WIDTH - mario_rect.width))
        for obs in all_obstacles:
            if mario_rect.colliderect(obs):
                if mario_vx > 0:
                    mario_rect.right = obs.left
                elif mario_vx < 0:
                    mario_rect.left = obs.right

        prev_mario_bottom = mario_rect.bottom
        step_y = math.ceil(mario_vy) if mario_vy > 0 else math.floor(mario_vy)
        mario_rect.y += step_y
        on_ground = False
        for obs in all_obstacles:
            if mario_rect.colliderect(obs):
                if mario_vy > 0:
                    mario_rect.bottom = obs.top
                    mario_vy = 0
                    on_ground = True
                elif mario_vy < 0:
                    # Corner correction to prevent snagging on block edges while jumping
                    overlap_left = mario_rect.right - obs.left
                    overlap_right = obs.right - mario_rect.left
                    nudged = False
                    if 0 < overlap_left <= 8:
                        test_rect = mario_rect.move(-overlap_left, 0)
                        if not any(test_rect.colliderect(o) for o in all_obstacles):
                            mario_rect.x -= overlap_left
                            nudged = True
                    elif 0 < overlap_right <= 8:
                        test_rect = mario_rect.move(overlap_right, 0)
                        if not any(test_rect.colliderect(o) for o in all_obstacles):
                            mario_rect.x += overlap_right
                            nudged = True
                    if not nudged:
                        mario_rect.top = obs.bottom
                        mario_vy = 0
                        for idx, b in enumerate(blocks):
                            if obs == b and idx not in hit_blocks:
                                hit_blocks.add(idx)
                                score += 50
                                add_popup(b.centerx, b.top - 10, "+50")
                                block_bumps[idx] = 10
                                spawn_mushroom(b)
                                break

        if not on_ground and mario_vy >= 0:
            ground_probe = mario_rect.move(0, 1)
            if any(ground_probe.colliderect(obs) for obs in all_obstacles):
                on_ground = True

        coyote_timer = 7 if on_ground else max(0, coyote_timer - 1)
        if on_ground and abs(mario_vx) > 5 and anim_tick % 3 == 0:
            spawn_burst(mario_rect.centerx, mario_rect.bottom, (230, 220, 200), 2)
        if combo_timer > 0:
            combo_timer -= 1
        else:
            combo = 0
        for pt in particles[:]:
            pt["x"] += pt["vx"]
            pt["y"] += pt["vy"]
            pt["vy"] += 0.3
            pt["life"] -= 1
            if pt["life"] <= 0:
                particles.remove(pt)
        camera_x = max(0, min(mario_rect.x - 300, LEVEL_WIDTH - WIDTH))

        for e in enemies:
            if e["alive"]:
                e["rect"].x += e["vx"]
                if e["rect"].left < 0:
                    e["rect"].left = 0
                    e["vx"] = abs(e["vx"])
                elif e["rect"].right > LEVEL_WIDTH:
                    e["rect"].right = LEVEL_WIDTH
                    e["vx"] = -abs(e["vx"])
                for obs in all_obstacles:
                    if e["rect"].colliderect(obs):
                        if e["vx"] > 0:
                            e["rect"].right = obs.left
                        else:
                            e["rect"].left = obs.right
                        e["vx"] *= -1
                        break

                e["vy"] = min(12, e["vy"] + 0.8)
                e["rect"].y += int(e["vy"])
                for obs in all_obstacles:
                    if e["rect"].colliderect(obs):
                        if e["vy"] > 0:
                            e["rect"].bottom = obs.top
                            e["vy"] = 0
                        elif e["vy"] < 0:
                            e["rect"].top = obs.bottom
                            e["vy"] = 0
                if e["rect"].top > HEIGHT:
                    e["alive"] = False
                    continue

                if mario_rect.colliderect(e["rect"]):
                    if mario_vy > 0 and prev_mario_bottom <= e["rect"].top + 14:
                        e["alive"] = False
                        mario_rect.bottom = e["rect"].top
                        mario_vy = -10
                        combo += 1
                        combo_timer = 90
                        pts = 100 * combo
                        score += pts
                        spawn_burst(e["rect"].centerx, e["rect"].top, GOOMBA_BROWN, 14)
                        add_popup(e["rect"].centerx, e["rect"].top - 10, "+%d x%d" % (pts, combo))
                    else:
                        player_death()

        for k in list(block_bumps):
            block_bumps[k] -= 1
            if block_bumps[k] <= 0:
                del block_bumps[k]

        for m in mushrooms[:]:
            r = m["rect"]
            if m["emerge"] < 30:
                # Animacion de salida: sube suavemente desde el bloque
                step = min(2, 30 - m["emerge"])
                r.y -= step
                m["emerge"] += step
                if m["emerge"] >= 30:
                    r.y = m["target_y"]
                    m["vx"] = 2 if mario_rect.centerx <= m["block"].centerx else -2
            else:
                r.x += m["vx"]
                for obs in all_obstacles:
                    if r.colliderect(obs):
                        if m["vx"] > 0:
                            r.right = obs.left
                        else:
                            r.left = obs.right
                        m["vx"] *= -1
                        break
                m["vy"] = min(12, m["vy"] + 0.8)
                r.y += int(m["vy"])
                for obs in all_obstacles:
                    if r.colliderect(obs):
                        if m["vy"] > 0:
                            r.bottom = obs.top
                        else:
                            r.top = obs.bottom
                        m["vy"] = 0
                if r.top > HEIGHT:
                    mushrooms.remove(m)
                    continue
            if m["emerge"] >= 12 and mario_rect.colliderect(r):
                lives += 1
                score += 1000
                add_popup(r.centerx, r.top - 10, "1UP")
                mushrooms.remove(m)

        for c in coins[:]:
            if mario_rect.colliderect(c):
                coins.remove(c)
                score += 200
                spawn_burst(c.centerx, c.centery, FLAG_YELLOW, 12)
                add_popup(c.centerx, c.top - 10, "+200")

        if mario_rect.y > HEIGHT:
            player_death()

        if mario_rect.colliderect(flag_rect) or mario_rect.colliderect(flag_base):
            won = True

        for p in popups[:]:
            p["y"] -= 2
            p["timer"] -= 1
            if p["timer"] <= 0:
                popups.remove(p)

    # Sky gradient background (smooth 4px bands + sun)
    for band_y in range(0, HEIGHT, 4):
        t = band_y / HEIGHT
        col = (
            int(SKY_TOP[0] + (SKY_BOTTOM[0] - SKY_TOP[0]) * t),
            int(SKY_TOP[1] + (SKY_BOTTOM[1] - SKY_TOP[1]) * t),
            int(SKY_TOP[2] + (SKY_BOTTOM[2] - SKY_TOP[2]) * t),
        )
        pygame.draw.rect(screen, col, (0, band_y, WIDTH, 4))
    pygame.draw.circle(screen, (255, 245, 190), (WIDTH - 110, 90), 34)
    pygame.draw.circle(screen, (255, 252, 225), (WIDTH - 110, 90), 24)

    # Parallax distant hills
    for hx in range(-300, 3600, 480):
        px = hx - int(camera_x * 0.25)
        if -300 <= px <= WIDTH + 300:
            pygame.draw.ellipse(screen, HILL_DARK, (px, 410, 260, 220))
            pygame.draw.ellipse(screen, HILL_LIGHT, (px + 180, 450, 180, 160))
            pygame.draw.ellipse(screen, (80, 200, 105), (px + 40, 425, 120, 50))
            pygame.draw.ellipse(screen, (30, 110, 55), (px + 70, 470, 14, 20))
            pygame.draw.ellipse(screen, (30, 110, 55), (px + 140, 480, 14, 20))

    # Parallax clouds with soft shadow
    for cx in range(-200, 3500, 380):
        px = cx - int(camera_x * 0.45)
        if -160 <= px <= WIDTH + 160:
            pygame.draw.ellipse(screen, (200, 220, 250), (px + 4, 90, 90, 32))
            pygame.draw.ellipse(screen, (220, 235, 255), (px + 4, 86, 84, 32))
            pygame.draw.ellipse(screen, WHITE, (px, 80, 84, 32))
            pygame.draw.ellipse(screen, WHITE, (px + 18, 66, 48, 36))
            pygame.draw.ellipse(screen, WHITE, (px + 44, 72, 42, 30))
            pygame.draw.ellipse(screen, (245, 250, 255), (px + 24, 70, 22, 10))

    # Ground platforms with brick texture & layered grass
    for p in platforms:
        px = p.x - camera_x
        if -40 <= px <= WIDTH:
            pygame.draw.rect(screen, GROUND_BROWN, (px, p.y, p.width, p.height))
            pygame.draw.rect(screen, (196, 106, 50), (px, p.y + 12, p.width, 2))
            pygame.draw.rect(screen, (196, 106, 50), (px, p.y + 36, p.width, 2))
            pygame.draw.rect(screen, GROUND_DARK, (px, p.y + 32, p.width, 2))
            pygame.draw.rect(screen, GROUND_DARK, (px, p.y + 56, p.width, 2))
            pygame.draw.rect(screen, GROUND_DARK, (px + 19, p.y + 12, 2, 20))
            pygame.draw.rect(screen, GROUND_DARK, (px + 38, p.y + 34, 2, 22))
            pygame.draw.rect(screen, GROUND_DARK, (px, p.y + 78, p.width, 2))
            pygame.draw.rect(screen, GROUND_DARK, (px + 9, p.y + 58, 2, 20))
            pygame.draw.rect(screen, (140, 66, 24), (px + 22, p.y + 18, 3, 3))
            pygame.draw.rect(screen, (85, 42, 18), (px, p.y + 12, p.width, 4))
            pygame.draw.rect(screen, GRASS_GREEN, (px, p.y, p.width, 12))
            pygame.draw.rect(screen, GRASS_LIGHT, (px, p.y, p.width, 4))
            for gx in range(3, p.width, 9):
                pygame.draw.polygon(screen, GRASS_GREEN, [(px + gx, p.y + 12), (px + gx + 3, p.y + 18), (px + gx + 6, p.y + 12)])

    # Question & used blocks with 3D bevel
    for idx, b in enumerate(blocks):
        bx = b.x - camera_x
        if -40 <= bx <= WIDTH:
            if idx in hit_blocks:
                pygame.draw.rect(screen, (135, 90, 50), (bx, b.y, b.width, b.height))
                pygame.draw.rect(screen, (95, 60, 30), (bx, b.y, b.width, b.height), 2)
                for rx, ry in ((5, 5), (31, 5), (5, 31), (31, 31)):
                    pygame.draw.rect(screen, (80, 50, 25), (bx + rx, b.y + ry, 4, 4))
            else:
                pulse = int(12 * math.sin(anim_tick * 0.12))
                gold_col = (min(255, BLOCK_GOLD[0] + pulse), min(255, BLOCK_GOLD[1] + pulse), max(0, BLOCK_GOLD[2]))
                pygame.draw.rect(screen, gold_col, (bx, b.y, b.width, b.height))
                pygame.draw.rect(screen, (255, 235, 155), (bx + 2, b.y + 2, b.width - 4, 4))
                pygame.draw.rect(screen, BLOCK_SHADOW, (bx + 2, b.y + b.height - 6, b.width - 4, 4))
                pygame.draw.rect(screen, BLACK, (bx, b.y, b.width, b.height), 2)
                for rx, ry in ((4, 4), (b.width - 8, 4), (4, b.height - 8), (b.width - 8, b.height - 8)):
                    pygame.draw.rect(screen, BLOCK_SHADOW, (bx + rx, b.y + ry, 4, 4))
                    pygame.draw.rect(screen, (255, 235, 160), (bx + rx, b.y + ry, 2, 2))
                q_surf = popup_font.render("?", True, WHITE)
                q_shadow = popup_font.render("?", True, BLOCK_SHADOW)
                screen.blit(q_shadow, q_shadow.get_rect(center=(bx + 21, b.y + 21)))
                screen.blit(q_surf, q_surf.get_rect(center=(bx + 20, b.y + 20)))

    # Pipes with 3D cylindrical highlights
    for p in pipes:
        px = p.x - camera_x
        if -80 <= px <= WIDTH + 20:
            pygame.draw.rect(screen, PIPE_GREEN, (px, p.y, p.width, p.height))
            pygame.draw.rect(screen, PIPE_LIGHT, (px + 8, p.y, 10, p.height))
            pygame.draw.rect(screen, PIPE_LIGHT, (px + 22, p.y, 4, p.height))
            pygame.draw.rect(screen, (200, 255, 200), (px + 10, p.y + 22, 3, p.height - 24))
            pygame.draw.rect(screen, PIPE_DARK, (px + p.width - 12, p.y, 12, p.height))
            pygame.draw.rect(screen, (15, 70, 25), (px + 2, p.y + 22, p.width - 4, 5))
            pygame.draw.rect(screen, BLACK, (px, p.y, p.width, p.height), 2)
            # Pipe lip
            pygame.draw.rect(screen, PIPE_GREEN, (px - 5, p.y, p.width + 10, 22))
            pygame.draw.rect(screen, PIPE_LIGHT, (px + 3, p.y + 2, 12, 18))
            pygame.draw.rect(screen, PIPE_DARK, (px + p.width - 8, p.y + 2, 12, 18))
            pygame.draw.rect(screen, BLACK, (px - 5, p.y, p.width + 10, 22), 2)

    # Flagpole with golden finial & waving flag
    fx = flag_rect.x - camera_x
    pygame.draw.rect(screen, (220, 220, 230), (fx, flag_rect.y, flag_rect.width, flag_rect.height))
    pygame.draw.rect(screen, WHITE, (fx + 2, flag_rect.y, 3, flag_rect.height))
    pygame.draw.circle(screen, FLAG_YELLOW, (fx + 5, flag_rect.y - 4), 9)
    pygame.draw.circle(screen, BLACK, (fx + 5, flag_rect.y - 4), 9, 2)
    pygame.draw.rect(screen, BLOCK_GOLD, (flag_base.x - camera_x, flag_base.y, flag_base.width, flag_base.height))
    pygame.draw.rect(screen, BLACK, (flag_base.x - camera_x, flag_base.y, flag_base.width, flag_base.height), 2)
    wave = int(math.sin(anim_tick * 0.12) * 4)
    pygame.draw.polygon(screen, MARIO_RED, [
        (fx, flag_rect.y + 6),
        (fx - 38, flag_rect.y + 20 + wave),
        (fx, flag_rect.y + 36)
    ])

    # Spinning coins
    coin_scale = max(0.25, abs(math.cos(anim_tick * 0.1)))
    for c in coins:
        cx = c.centerx - camera_x
        cw = max(4, int(c.width * coin_scale))
        coin_draw = pygame.Rect(cx - cw // 2, c.y, cw, c.height)
        pygame.draw.ellipse(screen, FLAG_YELLOW, coin_draw)
        pygame.draw.ellipse(screen, BLOCK_SHADOW, coin_draw, 2)
        if cw > 8:
            pygame.draw.rect(screen, WHITE, (cx - 1, c.y + 5, 2, c.height - 10))
        pygame.draw.circle(screen, WHITE, (cx - cw // 4, c.y + 5), 2)
        spark = (anim_tick // 6 + c.x // 40) % 6
        if spark == 0:
            pygame.draw.line(screen, WHITE, (cx + 8, c.y - 4), (cx + 8, c.y + 2), 1)
            pygame.draw.line(screen, WHITE, (cx + 5, c.y - 1), (cx + 11, c.y - 1), 1)

    # Detailed animated Goombas
    walk_step = (anim_tick // 8) % 2
    for e in enemies:
        if e["alive"]:
            ex = e["rect"].x - camera_x
            ey = e["rect"].y
            # Feet
            foot_off = 2 if walk_step == 0 else -2
            pygame.draw.ellipse(screen, GOOMBA_DARK, (ex + 2 + foot_off, ey + 22, 11, 8))
            pygame.draw.ellipse(screen, GOOMBA_DARK, (ex + 17 - foot_off, ey + 22, 11, 8))
            # Stem / body
            pygame.draw.rect(screen, (235, 200, 155), (ex + 7, ey + 15, 16, 10))
            # Mushroom cap
            pygame.draw.ellipse(screen, GOOMBA_BROWN, (ex, ey, e["rect"].width, 20))
            pygame.draw.ellipse(screen, (200, 100, 48), (ex + 5, ey + 2, 12, 6))
            pygame.draw.ellipse(screen, GOOMBA_DARK, (ex + e["rect"].width - 11, ey + 4, 7, 5))
            pygame.draw.ellipse(screen, BLACK, (ex, ey, e["rect"].width, 20), 1)
            # Eyes & angry brows
            pygame.draw.rect(screen, WHITE, (ex + 6, ey + 9, 5, 7))
            pygame.draw.rect(screen, WHITE, (ex + 19, ey + 9, 5, 7))
            pygame.draw.rect(screen, BLACK, (ex + 8, ey + 11, 3, 4))
            pygame.draw.rect(screen, BLACK, (ex + 19, ey + 11, 3, 4))
            pygame.draw.line(screen, BLACK, (ex + 5, ey + 7), (ex + 13, ey + 10), 2)
            pygame.draw.line(screen, BLACK, (ex + 25, ey + 7), (ex + 17, ey + 10), 2)

    # Mario animated sprite
    mx = mario_rect.x - camera_x
    my = mario_rect.y
    is_moving = mario_vx != 0 and on_ground
    run_period = 4 if abs(mario_vx) > 5 else 6
    walk_phase = (anim_tick // run_period) % 4
    stride = (0, 4, 0, -4)[walk_phase] if is_moving else 0
    bob = 1 if (is_moving and walk_phase in (1, 3)) else 0
    if not on_ground:
        stride = 4 if mario_vy < 0 else -4
    my += bob
    # Cap
    pygame.draw.ellipse(screen, (0, 0, 0, 60) if False else (30, 90, 40), (mx - 1, my + 38, 32, 6))
    pygame.draw.rect(screen, MARIO_RED, (mx + 4, my, 22, 8))
    pygame.draw.rect(screen, (255, 90, 110), (mx + 6, my + 1, 10, 2))
    pygame.draw.rect(screen, MARIO_RED, (mx + (8 if facing_right else 0), my + 5, 22, 4))
    pygame.draw.rect(screen, WHITE, (mx + (13 if facing_right else 11), my + 2, 5, 4))
    # Face
    pygame.draw.rect(screen, MARIO_SKIN, (mx + 4, my + 9, 22, 11))
    eye_x = mx + (19 if facing_right else 7)
    pygame.draw.rect(screen, BLACK, (eye_x, my + 10, 3, 4))
    pygame.draw.rect(screen, WHITE, (eye_x + (1 if facing_right else 0), my + 10, 1, 1))
    pygame.draw.rect(screen, (240, 150, 130), (mx + (21 if facing_right else 5), my + 14, 4, 2))
    pygame.draw.rect(screen, (150, 80, 30), (mx + 4, my + 9, 22, 2))
    mustache_x = mx + (14 if facing_right else 4)
    pygame.draw.rect(screen, BLACK, (mustache_x, my + 15, 12, 3))
    # Shirt, arms & Overalls
    pygame.draw.rect(screen, MARIO_RED, (mx + 3, my + 20, 24, 8))
    arm_y = my + (15 if not on_ground else (21 + (-2 if walk_phase in (1, 3) and is_moving else 0)))
    pygame.draw.rect(screen, MARIO_SKIN, (mx + (23 if facing_right else 2), arm_y, 5, 5))
    pygame.draw.rect(screen, MARIO_BLUE, (mx + 6, my + 22, 18, 12))
    pygame.draw.rect(screen, FLAG_YELLOW, (mx + 8, my + 25, 3, 3))
    pygame.draw.rect(screen, FLAG_YELLOW, (mx + 19, my + 25, 3, 3))
    # Shoes (animated stride)
    lift_a = 2 if (is_moving and walk_phase == 1) else 0
    lift_b = 2 if (is_moving and walk_phase == 3) else 0
    pygame.draw.rect(screen, MARIO_SHOE, (mx + 1 + stride, my + 34 - lift_a, 12, 6))
    pygame.draw.rect(screen, MARIO_SHOE, (mx + 17 - stride, my + 34 - lift_b, 12, 6))
    pygame.draw.rect(screen, (160, 80, 30), (mx + 1 + stride, my + 34 - lift_a, 12, 2))
    pygame.draw.rect(screen, (160, 80, 30), (mx + 17 - stride, my + 34 - lift_b, 12, 2))
    pygame.draw.rect(screen, BLACK, (mx + 3, my + 20, 24, 14), 1)

    for pt in particles:
        size = max(1, pt["life"] // 8)
        pygame.draw.rect(screen, pt["color"], (int(pt["x"] - camera_x), int(pt["y"]), size, size))

    for p in popups:
        px = p["x"] - camera_x + int(math.sin(p["timer"] * 0.6) * 4)
        pop_shadow = popup_font.render(p["text"], True, BLACK)
        pop_surf = popup_font.render(p["text"], True, WHITE)
        screen.blit(pop_shadow, (px - pop_surf.get_width() // 2 + 1, p["y"] + 1))
        screen.blit(pop_surf, (px - pop_surf.get_width() // 2, p["y"]))

    hud_bg = pygame.Surface((270, 38), pygame.SRCALPHA)
    hud_bg.fill((0, 0, 0, 90))
    screen.blit(hud_bg, (12, 12))
    score_surf = font.render(f"SCORE: {score}   LIVES: {lives}", True, WHITE)
    screen.blit(score_surf, (22, 18))
    if combo > 1:
        combo_surf = font.render(f"COMBO x{combo}!", True, FLAG_YELLOW)
        screen.blit(combo_surf, (22, 56))

    if won or game_over:
        overlay = pygame.Surface((WIDTH, 70), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 140))
        screen.blit(overlay, (0, HEIGHT // 2 - 35))
        msg = "YOU WIN! Press R to restart" if won else "GAME OVER! Press R to restart"
        msg_surf = font.render(msg, True, WHITE)
        screen.blit(msg_surf, msg_surf.get_rect(center=(WIDTH // 2, HEIGHT // 2)))

    pygame.display.flip()

pygame.quit()
sys.exit()
