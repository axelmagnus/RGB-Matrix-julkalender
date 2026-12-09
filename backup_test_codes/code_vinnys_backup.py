import time
import adafruit_imageload
import displayio
import rainbowio
import supervisor
from adafruit_matrixportal.matrix import Matrix

supervisor.runtime.autoreload = True

DISPLAY_WIDTH = 64
DISPLAY_HEIGHT = 32

matrix = Matrix(width=DISPLAY_WIDTH, height=DISPLAY_HEIGHT, bit_depth=4)
display = matrix.display
display.brightness = 0.3

logo, _ = adafruit_imageload.load("vinnys 64x22.bmp")
logo_width = logo.width
logo_height = logo.height

bitmap = displayio.Bitmap(logo_width, logo_height, 256)
palette = displayio.Palette(256)
for y in range(logo_height):
    for x in range(logo_width):
        brightness = logo[x, y] >> 4
        if brightness:
            hue = x // 4
            bitmap[x, y] = hue * 15 + brightness

tile_grid = displayio.TileGrid(
    bitmap,
    pixel_shader=palette,
    x=DISPLAY_WIDTH,
    y=(DISPLAY_HEIGHT - logo_height) // 2,
)
group = displayio.Group()
group.append(tile_grid)
display.root_group = group

rainbow_offset = 0
position = 0
hold_frames = 60
cycle_length = logo_width * 2 + hold_frames

while True:
    for hue in range(16):
        color = rainbowio.colorwheel((hue * 16 + rainbow_offset) & 0xFF)
        red = (color >> 16) & 0xFF
        green = (color >> 8) & 0xFF
        blue = color & 0xFF
        for brightness in range(1, 16):
            palette[hue * 15 + brightness] = (
                ((red * brightness // 15) << 16)
                | ((green * brightness // 15) << 8)
                | (blue * brightness // 15)
            )

    if position < logo_width:
        tile_grid.x = DISPLAY_WIDTH - position
    elif position < logo_width + hold_frames:
        tile_grid.x = 0
    else:
        tile_grid.x = -(position - logo_width - hold_frames + 1)

    position = (position + 1) % cycle_length
    rainbow_offset = (rainbow_offset + 4) & 0xFF
    time.sleep(0.06)
