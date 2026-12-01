"""Loves me, loves me not - pixel art en pygame.
Installation : pip install pygame
Contrôles : clic / Espace = arracher un pétale, R = recommencer, Échap = quitter
"""
import math
import random
import sys
import pygame

W, H, SCALE = 180, 240, 3  # résolution interne (pixel art) et zoom
N_PETALS = 12
CX, CY = 90, 108  # centre de la fleur
STEM_BOTTOM = (90, 208)
LOVES_COLOR = (255, 143, 192)  # #ff8fc0
NOT_COLOR = (169, 188, 255)  # #a9bcff
IDLE_COLOR = (192, 224, 36)

pygame.init()
info = pygame.display.Info()
start_scale = max(1, int(min(info.current_w * 0.8 // W, info.current_h * 0.8 // H)))
screen = pygame.display.set_mode((W * start_scale, H * start_scale), pygame.RESIZABLE)
pygame.display.set_caption("Loves me, loves me not")
buf = pygame.Surface((W, H))
clock = pygame.time.Clock()
font = pygame.font.SysFont("consolas,couriernew,monospace", 18, bold=True)

# ---------- décor statique ----------
BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def make_background():
    bg = pygame.Surface((W, H))
    top, bottom = (8, 12, 58), (110, 70, 150)
    bands = 7
    for y in range(H):
        t = min(1.0, y / (H * 0.8))
        v = t * bands
        i = int(v)
        frac = v - i
        for x in range(W):
            k = i + (1 if frac > BAYER[y % 4][x % 4] / 16 else 0)
            bg.set_at((x, y), lerp(top, bottom, min(k, bands) / bands))
    # collines
    for x in range(W):
        y1 = int(172 + 9 * math.sin(x * 0.035) + 5 * math.sin(x * 0.09 + 1))
        pygame.draw.line(bg, (28, 38, 110), (x, y1), (x, H))
        y2 = int(190 + 4 * math.sin(x * 0.06 + 2))
        pygame.draw.line(bg, (20, 70, 50), (x, y2), (x, H))
    # sol
    pygame.draw.rect(bg, (30, 90, 40), (0, 200, W, H - 200))
    return bg


random.seed(4)
BG = make_background()
STARS = [(random.randint(2, W - 2), random.randint(2, 120), random.random() * 6.28)
         for _ in range(45)]
GRASS = [(random.randint(0, W), random.randint(194, 232), random.randint(3, 9),
          random.choice([(60, 150, 60), (40, 120, 50), (90, 180, 70)]),
          random.random() * 6.28)
         for _ in range(70)]
random.seed()

# ---------- (bagian di bawah ini dilengkapi ulang) ----------
PETAL_LEN = 26
PETAL_W = 6
PETAL_COLOR = (250, 246, 255)
PETAL_SHADE = (205, 200, 235)


def draw_petal(surf, x0, y0, ang, color=PETAL_COLOR, shade=PETAL_SHADE, length=PETAL_LEN):
    """Pétale pixel art : une suite de petits disques le long d'un rayon."""
    dx, dy = math.cos(ang), math.sin(ang)
    for i in range(0, length + 1):
        w = PETAL_W * math.sin(math.pi * (i + 2) / (length + 4))
        px, py = x0 + dx * i, y0 + dy * i
        pygame.draw.circle(surf, shade, (round(px), round(py)), max(1, round(w)))
    for i in range(0, length + 1):
        w = PETAL_W * math.sin(math.pi * (i + 2) / (length + 4)) - 1.2
        if w > 0.5:
            px, py = x0 + dx * i - 0.6, y0 + dy * i - 0.6
            pygame.draw.circle(surf, color, (round(px), round(py)), round(w))


def draw_center(surf):
    pygame.draw.circle(surf, (170, 110, 20), (CX, CY), 10)
    pygame.draw.circle(surf, (240, 180, 40), (CX, CY), 9)
    for y in range(CY - 9, CY + 10):
        for x in range(CX - 9, CX + 10):
            d = (x - CX) ** 2 + (y - CY) ** 2
            if d <= 70 and BAYER[y % 4][x % 4] < 5:
                surf.set_at((x, y), (255, 220, 90))
            elif 50 < d <= 81 and BAYER[y % 4][x % 4] > 9:
                surf.set_at((x, y), (200, 130, 30))


def draw_stem(surf, t):
    sway = math.sin(t * 1.3) * 1.5
    pts = []
    for i in range(21):
        f = i / 20
        x = CX + sway * (1 - f) + math.sin(f * 3.0) * 3 * f
        y = CY + (STEM_BOTTOM[1] - CY) * f
        pts.append((round(x), round(y)))
    pygame.draw.lines(surf, (40, 120, 50), False, pts, 3)
    pygame.draw.lines(surf, (80, 170, 70), False, [(x - 1, y) for x, y in pts], 1)
    # feuilles
    for (lx, ly, side) in ((pts[12][0], pts[12][1], -1), (pts[15][0], pts[15][1], 1)):
        leaf = [(lx, ly), (lx + side * 8, ly - 7), (lx + side * 16, ly - 5),
                (lx + side * 9, ly + 1)]
        pygame.draw.polygon(surf, (50, 140, 60), leaf)
        pygame.draw.line(surf, (90, 180, 70), (lx, ly), (lx + side * 13, ly - 5))


class Falling:
    def __init__(self, ang):
        self.ang = ang
        self.x = CX + math.cos(ang) * 6
        self.y = CY + math.sin(ang) * 6
        self.vx = math.cos(ang) * 0.9 + random.uniform(-0.3, 0.3)
        self.vy = -1.2 + math.sin(ang) * 0.6
        self.spin = random.uniform(-0.08, 0.08)
        self.phase = random.random() * 6.28
        self.life = 0

    def update(self):
        self.life += 1
        self.vy = min(self.vy + 0.05, 0.9)
        self.vx *= 0.98
        self.x += self.vx + math.sin(self.life * 0.08 + self.phase) * 0.5
        self.y += self.vy
        self.ang += self.spin
        return self.y < 205

    def draw(self, surf):
        draw_petal(surf, self.x, self.y, self.ang, length=18)


class Heart:
    def __init__(self):
        self.x = CX + random.uniform(-40, 40)
        self.y = CY + random.uniform(-10, 30)
        self.vy = random.uniform(-0.9, -0.4)
        self.life = random.randint(60, 120)

    def update(self):
        self.y += self.vy
        self.x += math.sin(self.y * 0.15) * 0.4
        self.life -= 1
        return self.life > 0

    def draw(self, surf):
        x, y = round(self.x), round(self.y)
        for dx, dy in ((-1, 0), (1, 0), (-2, -1), (-1, -1), (1, -1), (2, -1),
                       (0, 1), (-1, 1), (1, 1), (0, 2), (0, 0)):
            surf.set_at((x + dx, y + dy), LOVES_COLOR)


def new_game():
    n = random.randint(N_PETALS - 2, N_PETALS + 1)  # jumlah kelopak acak → hasil tidak selalu sama
    off = random.random() * 6.28
    return {
        "petals": [off + i * 2 * math.pi / n for i in range(n)],
        "plucked": 0,
        "falling": [],
        "hearts": [],
        "msg": "click to pluck",
        "color": IDLE_COLOR,
        "done": False,
    }


def pluck(g):
    if g["done"] or not g["petals"]:
        return
    ang = g["petals"].pop(random.randrange(len(g["petals"])))
    g["falling"].append(Falling(ang))
    g["plucked"] += 1
    loves = g["plucked"] % 2 == 1
    g["color"] = LOVES_COLOR if loves else NOT_COLOR
    if not g["petals"]:
        g["done"] = True
        g["msg"] = "LOVES ME! <3" if loves else "loves me not..."
        if loves:
            g["hearts"] = [Heart() for _ in range(25)]
    else:
        g["msg"] = "loves me" if loves else "loves me not"


game = new_game()
t = 0.0
while True:
    for e in pygame.event.get():
        if e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE):
            pygame.quit()
            sys.exit()
        if e.type == pygame.KEYDOWN and e.key == pygame.K_SPACE:
            pluck(game)
        if e.type == pygame.KEYDOWN and e.key == pygame.K_r:
            game = new_game()
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            pluck(game)

    t += clock.get_time() / 1000

    # --- dessin sur le buffer pixel art ---
    buf.blit(BG, (0, 0))
    for sx, sy, ph in STARS:
        b = 0.5 + 0.5 * math.sin(t * 2 + ph)
        c = lerp((60, 60, 120), (255, 255, 230), b)
        buf.set_at((sx, sy), c)
        if b > 0.92:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                buf.set_at((sx + dx, sy + dy), (150, 150, 200))
    for gx, gy, gh, gc, ph in GRASS:
        tip = gx + math.sin(t * 1.5 + ph) * 2
        pygame.draw.line(buf, gc, (gx, gy), (round(tip), gy - gh))

    draw_stem(buf, t)
    for ang in game["petals"]:
        draw_petal(buf, CX + math.cos(ang) * 6, CY + math.sin(ang) * 6, ang)
    draw_center(buf)

    game["falling"] = [p for p in game["falling"] if p.update()]
    for p in game["falling"]:
        p.draw(buf)
    game["hearts"] = [h for h in game["hearts"] if h.update()]
    for h in game["hearts"]:
        h.draw(buf)

    # --- mise à l'échelle entière + centrage ---
    sw, sh = screen.get_size()
    scale = max(1, min(sw // W, sh // H))
    screen.fill((0, 0, 0))
    scaled = pygame.transform.scale(buf, (W * scale, H * scale))
    ox, oy = (sw - W * scale) // 2, (sh - H * scale) // 2
    screen.blit(scaled, (ox, oy))

    # --- texte ---
    txt = font.render(game["msg"], True, game["color"])
    shadow = font.render(game["msg"], True, (10, 10, 30))
    tx = ox + (W * scale - txt.get_width()) // 2
    ty = oy + 18 * scale
    screen.blit(shadow, (tx + 2, ty + 2))
    screen.blit(txt, (tx, ty))
    hint = "R = restart   Esc = quit" if game["done"] else f"{len(game['petals'])} petals left"
    h = font.render(hint, True, (200, 200, 230))
    screen.blit(h, (ox + (W * scale - h.get_width()) // 2, oy + H * scale - 30))

    pygame.display.flip()
    clock.tick(60)
