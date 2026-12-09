import random
import time
import displayio
import rainbowio
import supervisor
from adafruit_matrixportal.matrix import Matrix

supervisor.runtime.autoreload = True

WIDTH = 64
HEIGHT = 32
MAX_AGE = 15
RANDOM_START_CELLS = 100
MAX_REPEAT_ITERATIONS = 10

FONT = {
    " ": ("0000", "0000", "0000", "0000", "0000"),
    "A": ("0110", "1001", "1111", "1001", "1001"),
    "E": ("1111", "1000", "1110", "1000", "1111"),
    "F": ("1111", "1000", "1110", "1000", "1000"),
    "G": ("0111", "1000", "1011", "1001", "0111"),
    "I": ("1111", "0010", "0010", "0010", "1111"),
    "K": ("1001", "1010", "1100", "1010", "1001"),
    "L": ("1000", "1000", "1000", "1000", "1111"),
    "M": ("1001", "1111", "1111", "1001", "1001"),
    "N": ("1001", "1101", "1011", "1001", "1001"),
    "O": ("0110", "1001", "1001", "1001", "0110"),
    "P": ("1110", "1001", "1110", "1000", "1000"),
    "T": ("1111", "0010", "0010", "0010", "0010"),
    "U": ("1001", "1001", "1001", "1001", "0110"),
}

matrix = Matrix(width=WIDTH, height=HEIGHT, bit_depth=4)
display = matrix.display
display.brightness = 0.3

bitmap = displayio.Bitmap(WIDTH, HEIGHT, MAX_AGE + 1)
palette = displayio.Palette(MAX_AGE + 1)
palette[0] = 0x000000
for age in range(1, MAX_AGE + 1):
    palette[age] = rainbowio.colorwheel(age * 17)

tile_grid = displayio.TileGrid(bitmap, pixel_shader=palette)
text_bitmap = displayio.Bitmap(WIDTH, HEIGHT, 2)
text_palette = displayio.Palette(2)
text_palette[0] = 0x000000
text_palette.make_transparent(0)
text_palette[1] = 0xA000FF
text_grid = displayio.TileGrid(text_bitmap, pixel_shader=text_palette)
group = displayio.Group()
group.append(tile_grid)
group.append(text_grid)
display.root_group = group


def seed_cells():
    cells = [[0] * WIDTH for _ in range(HEIGHT)]
    text_bitmap.fill(0)
    for text, top in (("PAULI TEKNIK", 8), ("GAME OF LIFE", 19)):
        text_width = len(text) * 5 - 1
        left = (WIDTH - text_width) // 2
        for letter in text:
            for row, pattern in enumerate(FONT[letter]):
                for column, pixel in enumerate(pattern):
                    if pixel == "1":
                        cells[top + row][left + column] = 1
                        text_bitmap[left + column, top + row] = 1
            left += 5

    added = 0
    while added < RANDOM_START_CELLS:
        x = random.randrange(WIDTH)
        y = random.randrange(HEIGHT)
        if not cells[y][x]:
            cells[y][x] = 1
            added += 1

    for y in range(HEIGHT):
        for x in range(WIDTH):
            bitmap[x, y] = cells[y][x]
    return cells


cells = seed_cells()
time.sleep(1.5)
text_grid.hidden = True

def next_generation(cells):
    next_cells = [[0] * WIDTH for _ in range(HEIGHT)]
    living = 0

    for y in range(HEIGHT):
        for x in range(WIDTH):
            neighbors = 0
            for dy in (-1, 0, 1):
                ny = y + dy
                if 0 <= ny < HEIGHT:
                    for dx in (-1, 0, 1):
                        nx = x + dx
                        if (dx or dy) and 0 <= nx < WIDTH and cells[ny][nx]:
                            neighbors += 1

            previous_age = cells[y][x]
            if neighbors == 3 or (previous_age and neighbors == 2):
                age = min(previous_age + 1, MAX_AGE) if previous_age else 1
                living += 1
            else:
                age = 0
            next_cells[y][x] = age

    return next_cells, living


def pattern_signature(cells):
    return bytes(1 if age else 0 for row in cells for age in row)


def show_seed():
    global cells
    cells = seed_cells()
    text_grid.hidden = False
    time.sleep(1.5)
    text_grid.hidden = True


previous_pattern = pattern_signature(cells)
two_back_pattern = None
repeat_count = 0

while True:
    cells, living = next_generation(cells)
    for y in range(HEIGHT):
        for x in range(WIDTH):
            bitmap[x, y] = cells[y][x]

    current_pattern = pattern_signature(cells)
    if current_pattern == previous_pattern or current_pattern == two_back_pattern:
        repeat_count += 1
    else:
        repeat_count = 0

    two_back_pattern = previous_pattern
    previous_pattern = current_pattern

    if living == 0 or repeat_count > MAX_REPEAT_ITERATIONS:
        show_seed()
        previous_pattern = pattern_signature(cells)
        two_back_pattern = None
        repeat_count = 0

    time.sleep(0.12)
