import pygame, random, math

pygame.init()
W, H = 1000, 600
screen = pygame.display.set_mode((W, H))
clock = pygame.time.Clock()

class Particle:
    def __init__(self, x, y, target_x, target_y):
        self.x, self.y = x, y
        self.tx, self.ty = target_x, target_y
        self.life = 255
        self.vx, self.vy = 0, 0
        self.size = random.randint(2,5)
        self.color = (255, 210, 100) #鎏金色

    def update(self):
        # 向目标点靠近
        dx = self.tx - self.x
        dy = self.ty - self.y
        self.vx += dx * 0.005
        self.vy += dy * 0.005
        self.x += self.vx
        self.y += self.vy
        self.life -= 1.2
        self.size *= 0.98

    def draw(self, surf):
        c = (*self.color, max(0, int(self.life)))
        s = pygame.Surface((self.size*2, self.size*2), pygame.SRCALPHA)
        pygame.draw.circle(s, c, (self.size, self.size), self.size)
        surf.blit(s, (self.x-self.size, self.y-self.size))

particles = []
t = 0
running = True
while running:
    for e in pygame.event.get():
        if e.type == pygame.QUIT:
            running = False
    # 半透明覆盖，拖尾效果
    overlay = pygame.Surface((W,H), pygame.SRCALPHA)
    overlay.fill((0,0,0,20))
    screen.blit(overlay, (0,0))

    # 用三角函数生成凤凰飞行曲线
    t += 0.03
    cx, cy = W//2, H//2
    tx = cx + 220 * math.cos(t)
    ty = cy + 90 * math.sin(t*2)
    # 持续发射粒子
    for _ in range(4):
        particles.append(Particle(random.randint(0,W), random.randint(0,H), tx, ty))

    for p in particles[:]:
        p.update()
        p.draw(screen)
        if p.life <= 0:
            particles.remove(p)

    pygame.display.flip()
    clock.tick(60)
pygame.quit()
