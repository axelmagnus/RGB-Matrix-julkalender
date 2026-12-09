import time
import displayio
import supervisor
from adafruit_matrixportal.matrix import Matrix

supervisor.runtime.autoreload = True

WIDTH = 64
HEIGHT = 32
FLIGHT = 44
BURST_LENGTH = 36
CYCLE = 180

matrix = Matrix(width=WIDTH, height=HEIGHT, bit_depth=4)
display = matrix.display
display.brightness = 0.3

palette = displayio.Palette(16)
palette[0] = 0x000000
palette[1] = 0x101830
palette[2] = 0x500000
palette[3] = 0xFF2020
palette[4] = 0x502000
palette[5] = 0xFF8800
palette[6] = 0x404000
palette[7] = 0xFFFF30
palette[8] = 0x003000
palette[9] = 0x40FF40
palette[10] = 0x003030
palette[11] = 0x40FFFF
palette[12] = 0x000040
palette[13] = 0x4080FF
palette[14] = 0x301030
palette[15] = 0xFFFFFF

background = displayio.Bitmap(WIDTH, HEIGHT, 16)
sparks = displayio.Bitmap(WIDTH, HEIGHT, 16)
for i in range(24):
    x = (i * 17 + 5) % WIDTH
    y = (i * 11 + 3) % (HEIGHT - 2)
    background[x, y] = 1

group = displayio.Group()
group.append(displayio.TileGrid(background, pixel_shader=palette))
group.append(displayio.TileGrid(sparks, pixel_shader=palette))
display.root_group = group

bursts = (
    (0, 8, 9, 3),
    (25, 18, 12, 5),
    (50, 29, 7, 7),
    (75, 39, 10, 9),
    (100, 53, 8, 11),
    (125, 45, 13, 13),
    (150, 28, 7, 15),
)

directions = (
    (1.0, 0.0), (0.92, -0.38), (0.71, -0.71), (0.38, -0.92),
    (0.0, -1.0), (-0.38, -0.92), (-0.71, -0.71), (-0.92, -0.38),
    (-1.0, 0.0), (-0.92, 0.38), (-0.71, 0.71), (-0.38, 0.92),
    (0.0, 1.0), (0.38, 0.92), (0.71, 0.71), (0.92, 0.38),
)


def put_pixel(x, y, color):
    x = int(round(x))
    y = int(round(y))
    if 0 <= x < WIDTH and 0 <= y < HEIGHT:
        sparks[x, y] = color


frame = 0
while True:
    sparks.fill(0)

    for star in range(4):
        if (frame + star * 13) % 31 == 0:
            put_pixel((star * 19 + 7) % WIDTH, (star * 9 + 4) % HEIGHT, 15)

    for start, center_x, peak_y, color in bursts:
        age = (frame - start) % CYCLE
        if age >= FLIGHT + BURST_LENGTH:
            continue

        if age < FLIGHT:
            y = HEIGHT - 1 - age * (HEIGHT - 1 - peak_y) / FLIGHT
            put_pixel(center_x, y, 15)
            for tail in range(1, 5):
                put_pixel(center_x, y + tail, color - 1)
            continue

        age -= FLIGHT
        for index, (dx, dy) in enumerate(directions):
            if age > 27 and index % 2:
                continue
            speed = 0.28 + (index % 4) * 0.06
            x = center_x + dx * speed * age
            y = peak_y + dy * speed * age + 0.012 * age * age
            for trail in (2, 4, 6):
                trail_age = max(0, age - trail)
                trail_x = center_x + dx * speed * trail_age
                trail_y = peak_y + dy * speed * trail_age + 0.012 * trail_age * trail_age
                put_pixel(trail_x, trail_y, color - 1)
            spark_color = 15 if index % 5 == 0 and age < 12 else color
            if age > 24:
                spark_color = color - 1
            put_pixel(x, y, spark_color)

    frame = (frame + 1) % CYCLE
    time.sleep(0.06)
