import math
import random
import sys
import pygame

# ============================================================
# 鎏金冰蓝凤凰：实体轮廓 + 内部粒子填充 + 羽片结构 + 流动尾羽
# Python 3.13 / pygame 2.6.1
# ============================================================

pygame.init()
W, H = 1200, 675
FPS = 60
screen = pygame.display.set_mode((W, H))
pygame.display.set_caption("鎏金冰蓝凤凰 · 实体粒子版")
clock = pygame.time.Clock()

BG = (2, 6, 20)
GOLD = (255, 190, 65)
GOLD_HI = (255, 232, 170)
BLUE = (35, 125, 255)
ICE = (115, 215, 255)
WHITE = (225, 246, 255)


def clamp(v):
    return max(0, min(255, int(v)))


def bezier(p0, p1, p2, p3, t):
    u = 1 - t
    return (
        u*u*u*p0[0] + 3*u*u*t*p1[0] + 3*u*t*t*p2[0] + t*t*t*p3[0],
        u*u*u*p0[1] + 3*u*u*t*p1[1] + 3*u*t*t*p2[1] + t*t*t*p3[1],
    )


def curve(points, n=40):
    return [bezier(*points, i/(n-1)) for i in range(n)]


def ribbon(points, width_start, width_end, n=45):
    """Convert a cubic centerline into a closed filled feather/ribbon polygon."""
    line = curve(points, n)
    left, right = [], []
    for i, (x, y) in enumerate(line):
        t = i/(len(line)-1)
        w = width_start*(1-t) + width_end*t
        a = line[max(0, i-1)]
        b = line[min(len(line)-1, i+1)]
        dx, dy = b[0]-a[0], b[1]-a[1]
        length = max(0.001, math.hypot(dx, dy))
        nx, ny = -dy/length, dx/length
        left.append((int(x+nx*w), int(y+ny*w)))
        right.append((int(x-nx*w), int(y-ny*w)))
    return left + right[::-1]


def glow_circle(dst, x, y, r, color, alpha=180):
    r = max(1, int(r))
    # Fast layered circles; the soft afterglow is also supplied by frame fading.
    pygame.draw.circle(dst, tuple(clamp(c*0.20) for c in color), (int(x), int(y)), r*3)
    pygame.draw.circle(dst, tuple(clamp(c*0.42) for c in color), (int(x), int(y)), r*2)
    pygame.draw.circle(dst, color, (int(x), int(y)), r)
    if r >= 2:
        pygame.draw.circle(dst, (255, 245, 220), (int(x), int(y)), max(1, r//2))


# Every polygon is an actual filled part of the bird, not just a decorative line.
# Regions are ordered from rear feathers to foreground head/body.
regions = []

def add_region(name, polygon, color, density, edge=True):
    poly = [(int(x*W), int(y*H)) for x, y in polygon]
    mask_surface = pygame.Surface((W, H), pygame.SRCALPHA)
    pygame.draw.polygon(mask_surface, (255, 255, 255, 255), poly)
    mask = pygame.mask.from_surface(mask_surface)
    bounds = mask.get_bounding_rects()
    if not bounds:
        return
    # Collect interior target pixels. The grid is deliberately denser for body/head.
    targets = []
    step = 2
    for y in range(max(0, bounds[0].top), min(H, bounds[0].bottom), step):
        for x in range(max(0, bounds[0].left), min(W, bounds[0].right), step):
            if mask.get_at((x, y)):
                targets.append((x, y))
    if not targets:
        return
    regions.append({
        "name": name, "poly": poly, "targets": targets,
        "color": color, "density": density, "edge": edge
    })


# --- Tail: long, separate tapered feathers sweeping right ---
add_region("tail_gold", ribbon(
    [(0.39,.53),(.56,.57),(.70,.72),(1.02,.78)], 13, 1), GOLD, 260)
add_region("tail_blue_1", ribbon(
    [(0.43,.48),(.60,.37),(.78,.40),(1.03,.28)], 17, 1), BLUE, 330)
add_region("tail_blue_2", ribbon(
    [(0.43,.52),(.62,.49),(.80,.57),(1.04,.49)], 14, 1), ICE, 290)
add_region("tail_blue_3", ribbon(
    [(0.42,.55),(.60,.65),(.82,.83),(1.03,.88)], 12, 1), BLUE, 270)
add_region("tail_gold_2", ribbon(
    [(0.35,.57),(.53,.76),(.72,.91),(.96,.96)], 8, 1), GOLD_HI, 190)

# --- Main raised wing: broad filled silhouette with feather tips ---
add_region("wing_main", [
    (.30,.46),(.34,.34),(.34,.23),(.40,.12),(.47,.08),
    (.45,.18),(.54,.12),(.51,.23),(.62,.19),(.58,.29),
    (.69,.30),(.64,.38),(.73,.43),(.63,.45),(.55,.43),
    (.48,.48),(.40,.50)
], BLUE, 620)

# Layered long flight feathers on the upper wing.
for i in range(5):
    y0 = .36 - i*.035
    y1 = .18 + i*.025
    add_region("wing_feather", ribbon(
        [(.35,y0),(.39,y1-.04),(.48,y1-.02),(.57+i*.018,y1+.11)],
        5.5, 0.8), ICE if i % 2 == 0 else BLUE, 105)

# --- Lower wing and shoulder feathers ---
add_region("wing_lower", [
    (.32,.48),(.40,.46),(.49,.48),(.57,.53),(.62,.62),
    (.54,.59),(.48,.56),(.43,.62),(.39,.55),(.34,.58)
], DEEP_BLUE if False else BLUE, 300)

for i in range(4):
    x = .37 + i*.045
    add_region("lower_feather", ribbon(
        [(x,.49),(x+.04,.54),(x+.10,.59),(x+.16,.63)],
        5, 0.5), ICE, 75)

# --- Chest / curved neck: joins head to torso ---
add_region("neck", [
    (.22,.34),(.25,.29),(.31,.32),(.34,.40),
    (.42,.47),(.49,.51),(.47,.57),(.39,.57),
    (.31,.51),(.25,.44)
], GOLD, 420)

# --- Main body, a clear filled oval/teardrop shape ---
body_poly = []
for i in range(50):
    a = math.tau*i/50
    body_poly.append((.405 + .105*math.cos(a), .515 + .055*math.sin(a)))
add_region("body", body_poly, ICE, 380)

# Golden breast patch.
add_region("breast", [
    (.25,.39),(.31,.38),(.37,.43),(.40,.51),
    (.37,.57),(.31,.53),(.27,.47)
], GOLD_HI, 180)

# --- Head and face, facing left ---
add_region("head", [
    (.255,.315),(.238,.286),(.205,.285),(.181,.302),
    (.155,.326),(.115,.339),(.151,.354),(.184,.350),
    (.208,.371),(.241,.361),(.263,.342)
], GOLD_HI, 230)

# Sharp beak makes the left-facing profile readable.
add_region("beak", [
    (.158,.326),(.105,.337),(.151,.349),(.178,.344)
], GOLD, 65)

# Crown / swept-back crest plumes.
for i, (y, endx, endy) in enumerate([
    (.300,.105,.215),(.309,.085,.248),(.318,.095,.279),(.327,.125,.300)
]):
    add_region("crest", ribbon(
        [(.238,y),(.205,y-.075),(.155,endy-.025),(endx,endy)],
        4.5-i*.5, .4), GOLD if i % 2 == 0 else GOLD_HI, 90)

# Eye is rendered separately as a bright point.
# Create particles for every region, sampling inside the filled polygon.
particles = []
for region in regions:
    count = region["density"]
    for _ in range(count):
        target = random.choice(region["targets"])
        particles.append({
            "region": region,
            "tx": float(target[0]), "ty": float(target[1]),
            "x": target[0] + random.uniform(-35, 35),
            "y": target[1] + random.uniform(-35, 35),
            "size": random.choices([1, 2, 3], [48, 42, 10])[0],
            "phase": random.random()*math.tau,
            "speed": random.uniform(.018, .055),
            "drift": random.uniform(1.0, 5.0),
        })


# Static star field.
stars = [(random.randrange(W), random.randrange(H),
          random.choice([1, 1, 1, 2]), random.random()*math.tau)
         for _ in range(310)]

# Draw a faint filled silhouette underneath particles to keep the bird readable.
silhouette = pygame.Surface((W, H), pygame.SRCALPHA)
for region in regions:
    pygame.draw.polygon(silhouette, (region["color"][0]//5,
                                     region["color"][1]//5,
                                     region["color"][2]//4, 75),
                        region["poly"])

# Fine feather shafts drawn over the filled wing.
def draw_feather_details(dst):
    shafts = [
        ([(.34,.43),(.39,.25),(.48,.17),(.56,.25)], ICE),
        ([(.36,.45),(.43,.31),(.53,.25),(.63,.34)], BLUE),
        ([(.37,.48),(.46,.40),(.56,.39),(.67,.43)], ICE),
        ([(.37,.52),(.44,.54),(.52,.59),(.59,.63)], BLUE),
    ]
    for pts, color in shafts:
        p = curve([(x*W,y*H) for x,y in pts], 45)
        pygame.draw.lines(dst, color, False, [(int(x),int(y)) for x,y in p], 2)


running = True
t = 0.0
while running:
    dt = min(clock.tick(FPS)/1000.0, .04)
    t += dt

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            running = False

    # Long persistence, but not so long that the silhouette becomes a blur.
    fade = pygame.Surface((W,H), pygame.SRCALPHA)
    fade.fill((*BG, 48))
    screen.blit(fade, (0,0))

    for sx, sy, r, phase in stars:
        tw = .55 + .45*math.sin(t*1.7 + phase)
        c = (int(65*tw), int(125*tw), int(190*tw))
        pygame.draw.circle(screen, c, (sx,sy), r)

    # Low-opacity filled body gives a continuous recognizable phoenix mass.
    screen.blit(silhouette, (0,0))
    draw_feather_details(screen)

    # Particle targets remain attached to their actual body/wing/tail regions.
    for p in particles:
        region = p["region"]
        # Gentle orbital shimmer around a fixed point inside the silhouette.
        p["phase"] += dt*p["speed"]*8
        ox = math.cos(p["phase"])*p["drift"]
        oy = math.sin(p["phase"]*1.3)*p["drift"]
        tx, ty = p["tx"]+ox, p["ty"]+oy

        dx, dy = tx-p["x"], ty-p["y"]
        p["x"] += dx*min(1, dt*5.5)
        p["y"] += dy*min(1, dt*5.5)

        color = region["color"]
        twinkle = .72 + .28*math.sin(p["phase"]*2)
        r = p["size"]
        # Warm gold head/neck; cold blue wings/tail.
        if region["name"] in ("head", "beak", "crest", "neck", "breast", "tail_gold", "tail_gold_2"):
            color = GOLD if random.random() < .72 else GOLD_HI
        else:
            color = ICE if random.random() < .48 else BLUE
        glow_circle(screen, p["x"], p["y"], r, color)

    # Bright eye and a crisp gold edge around the beak/head.
    pygame.draw.circle(screen, (255,250,215), (int(W*.192), int(H*.319)), 2)
    pygame.draw.line(screen, GOLD_HI,
                     (int(W*.157),int(H*.338)), (int(W*.108),int(H*.338)), 2)

    # Sparkles around the silhouette, especially along the streaming tail.
    if random.random() < 0.85:
        x = random.uniform(W*.12, W*.98)
        y = random.uniform(H*.12, H*.94)
        glow_circle(screen, x, y, random.choice([1,1,2]), random.choice([GOLD, ICE, WHITE]))

    pygame.display.flip()

pygame.quit()
sys.exit()
