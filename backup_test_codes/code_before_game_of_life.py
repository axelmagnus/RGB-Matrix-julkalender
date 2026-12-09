import math
import time
import displayio
import rainbowio
import supervisor
from adafruit_matrixportal.matrix import Matrix

supervisor.runtime.autoreload = True

WIDTH = 64
HEIGHT = 32

matrix = Matrix(width=WIDTH, height=HEIGHT, bit_depth=4)
display = matrix.display
display.brightness = 0.3

bitmap = displayio.Bitmap(WIDTH, HEIGHT, 256)
palette = displayio.Palette(256)
for i in range(256):
    palette[i] = rainbowio.colorwheel(i)

tile_grid = displayio.TileGrid(bitmap, pixel_shader=palette)
group = displayio.Group()
group.append(tile_grid)
display.root_group = group

x1, y1, vx1, vy1 = 10.0, 8.0, 0.7, 0.45
x2, y2, vx2, vy2 = 53.0, 24.0, -0.55, -0.6
frame = 0

while True:
    for y in range(HEIGHT):
        for x in range(WIDTH):
            dx1, dy1 = x - x1, y - y1
            dx2, dy2 = x - x2, y - y2
            d1 = dx1 * dx1 + dy1 * dy1
            d2 = dx2 * dx2 + dy2 * dy2
            if d1 < d2:
                distance = math.sqrt(d1)
                hue = int(distance * 16 - frame * 5) & 0xFF
            else:
                distance = math.sqrt(d2)
                hue = int(distance * 16 - frame * 5 + 128) & 0xFF
            bitmap[x, y] = hue

    x1 += vx1
    y1 += vy1
    x2 += vx2
    y2 += vy2

    if x1 < 2 or x1 > WIDTH - 3:
        vx1 = -vx1
    if y1 < 2 or y1 > HEIGHT - 3:
        vy1 = -vy1
    if x2 < 2 or x2 > WIDTH - 3:
        vx2 = -vx2
    if y2 < 2 or y2 > HEIGHT - 3:
        vy2 = -vy2

    frame += 1
    time.sleep(0.02)

