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

for y in range(HEIGHT):
    for x in range(WIDTH):
        bitmap[x, y] = (x * 4 + y * 2) & 0xFF

tile_grid = displayio.TileGrid(bitmap, pixel_shader=palette)
group = displayio.Group()
group.append(tile_grid)
display.root_group = group

offset = 0
while True:
    for i in range(256):
        palette[i] = rainbowio.colorwheel((i + offset) & 0xFF)
    offset = (offset + 2) & 0xFF
    time.sleep(0.03)
