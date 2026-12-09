import math
import time
import displayio
import rainbowio
import supervisor
from adafruit_matrixportal.matrix import Matrix

supervisor.runtime.autoreload = True

WIDTH = 64
HEIGHT = 32
CX = WIDTH // 2
CY = HEIGHT // 2

matrix = Matrix(width=WIDTH, height=HEIGHT, bit_depth=4)
display = matrix.display
display.brightness = 0.3

palette = displayio.Palette(16)
palette[0] = 0x000000
palette[1] = 0x102040
for i in range(2, 15):
    palette[i] = rainbowio.colorwheel(170 + (i - 2) * 7)
palette[15] = 0xFFFFFF

detector = displayio.Bitmap(WIDTH, HEIGHT, 16)
particles_bitmap = displayio.Bitmap(WIDTH, HEIGHT, 16)
for y in range(HEIGHT):
    for x in range(WIDTH):
        dx = x - CX
        dy = y - CY
        distance_squared = dx * dx + dy * dy
        if any(abs(distance_squared - radius * radius) <= radius for radius in (5, 10, 15)):
            detector[x, y] = 1

group = displayio.Group()
group.append(displayio.TileGrid(detector, pixel_shader=palette))
group.append(displayio.TileGrid(particles_bitmap, pixel_shader=palette))
display.root_group = group

directions = (
    (-0.95, -0.15), (-0.8, -0.55), (-0.55, -0.8), (-0.2, -0.35),
    (0.25, -0.75), (0.75, -0.6), (0.9, -0.2), (0.35, -0.15),
    (0.95, 0.2), (0.7, 0.65), (0.3, 0.85), (0.15, 0.35),
    (-0.3, 0.8), (-0.75, 0.55), (-0.9, 0.25), (-0.35, 0.15),
)
particles = []
for vx, vy in directions:
    speed = math.sqrt(vx * vx + vy * vy)
    color = 2 + min(12, int(speed * 12))
    particles.append((vx, vy, color))


def put_pixel(x, y, color):
    x = int(round(x))
    y = int(round(y))
    if 0 <= x < WIDTH and 0 <= y < HEIGHT:
        particles_bitmap[x, y] = color


frame = 0
while True:
    particles_bitmap.fill(0)

    if frame < 55:
        left_x = 4 + frame * 0.5
        right_x = WIDTH - 5 - frame * 0.5
        for trail in range(1, 5):
            put_pixel(left_x - trail, CY, 1)
            put_pixel(right_x + trail, CY, 1)
        put_pixel(left_x, CY, 12)
        put_pixel(right_x, CY, 14)
    elif frame < 62:
        radius = frame - 54
        put_pixel(CX, CY, 15)
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1),
                       (1, 1), (-1, 1), (1, -1), (-1, -1)):
            put_pixel(CX + dx * radius, CY + dy * radius, 15)
    else:
        age = frame - 62
        for vx, vy, color in particles:
            x = CX + vx * age
            y = CY + vy * age
            for trail in range(1, 4):
                put_pixel(x - vx * trail * 3, y - vy * trail * 3, 1)
            put_pixel(x, y, color)

    frame = (frame + 1) % 140
    time.sleep(0.08)
