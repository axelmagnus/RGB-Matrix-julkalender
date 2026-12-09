import math
import random
import time
from adafruit_matrixportal.matrix import Matrix
import adafruit_imageload
import board
import displayio
import digitalio
import rtc
import supervisor
import usb_cdc
import terminalio
import rainbowio
from adafruit_display_text.label import Label

supervisor.runtime.autoreload = True

if time.localtime().tm_year < 2026:
    rtc.RTC().datetime = time.struct_time((2026, 12, 9, 19, 10, 0, 2, 343, -1))

matrix = Matrix(width=64, height=32, bit_depth=6)
display = matrix.display
image, palette = adafruit_imageload.load("xmasicons256.png")
root_group = displayio.Group()
tile_grid = displayio.TileGrid(
    image,
    pixel_shader=palette,
    width=1,
    height=1,
    tile_width=32,
    tile_height=32,
    x=0,
    y=0,
)
root_group.append(tile_grid)

countdown_labels = []
for line, y in (("0", 4), ("days", 12), ("to", 20), ("Xmas", 28)):
    label = Label(terminalio.FONT, text=line, color=0xFF0000)
    label.anchor_point = (0.5, 0.5)
    label.anchored_position = (48, y)
    countdown_labels.append(label)
    root_group.append(label)

snow_bitmap = displayio.Bitmap(64, 32, 4)
snow_palette = displayio.Palette(4)
snow_palette[0] = 0x000000
snow_palette.make_transparent(0)
snow_palette[1] = 0xB8DFFF
snow_palette[2] = 0xE2F4FF
snow_palette[3] = 0xFFFFFF
snow_grid = displayio.TileGrid(snow_bitmap, pixel_shader=snow_palette)
root_group.append(snow_grid)
display.root_group = root_group

original_palette = [palette[i] for i in range(len(palette))]
flakes = []
for _ in range(16):
    flakes.append([
        random.random() * 64,
        random.random() * 32,
        2.0 + random.random() * 6.0,
        random.randrange(1, 4),
        _ % 2 == 0,
    ])
last_snow_update = time.monotonic()


def fade_palette(level):
    for i, color in enumerate(original_palette):
        red = ((color >> 16) & 0xFF) * level // 8
        green = ((color >> 8) & 0xFF) * level // 8
        blue = (color & 0xFF) * level // 8
        palette[i] = (red << 16) | (green << 8) | blue


def select_icon(new_idx):
    global pending_idx, fade_direction, last_fade_step
    pending_idx = new_idx % 16
    if fade_direction == 0 and pending_idx != idx:
        fade_direction = -1
        last_fade_step = time.monotonic()


def update_fade(now):
    global idx, fade_level, fade_direction, last_fade_step, last_icon_change
    if fade_direction == 0 or now - last_fade_step < 0.05:
        return

    last_fade_step = now
    fade_level += fade_direction
    fade_palette(fade_level)

    if fade_direction == -1 and fade_level == 0:
        idx = pending_idx
        tile_grid[0, 0] = idx
        fade_direction = 1
    elif fade_direction == 1 and fade_level == 8:
        fade_direction = 0
        last_icon_change = now
        if pending_idx != idx:
            fade_direction = -1


def days_until_christmas():
    now = time.localtime()
    if (now.tm_mon, now.tm_mday) == (12, 24):
        return 0
    year = now.tm_year + ((now.tm_mon, now.tm_mday) > (12, 24))
    xmas = time.mktime((year, 12, 24, 0, 0, 0, 0, 0, -1))
    now_sec = time.mktime(now)
    return max(0, int((xmas - now_sec) // 86400))


def update_snow(now):
    global last_snow_update
    delta = min(now - last_snow_update, 0.25)
    last_snow_update = now
    snow_bitmap.fill(0)

    for flake in flakes:
        previous_row = math.floor(flake[1])
        flake[1] += flake[2] * delta
        downward_steps = math.floor(flake[1]) - previous_row
        for _ in range(downward_steps):
            if random.random() < 0.20:
                flake[0] += random.choice((-1, 1))
        flake[0] %= 64

        if flake[1] >= 32:
            flake[0] = random.random() * 64
            flake[1] = -2

        x = int(round(flake[0]))
        y = int(round(flake[1]))
        pattern = ((0, 0), (-1, 0), (1, 0), (0, -1), (0, 1)) if flake[4] else ((0, 0),)
        for dx, dy in pattern:
            px = x + dx
            py = y + dy
            if 0 <= px < 64 and 0 <= py < 32:
                snow_bitmap[px, py] = flake[3]


idx = 0
serial = usb_cdc.console

button_up = digitalio.DigitalInOut(board.BUTTON_UP)
button_up.switch_to_input(pull=digitalio.Pull.UP)
button_down = digitalio.DigitalInOut(board.BUTTON_DOWN)
button_down.switch_to_input(pull=digitalio.Pull.UP)

up_raw = button_up.value
up_stable = up_raw
up_changed_at = time.monotonic()
down_raw = button_down.value
down_stable = down_raw
down_changed_at = time.monotonic()
last_icon_change = time.monotonic()
last_days = None
pending_idx = idx
fade_level = 8
fade_direction = 0
last_fade_step = time.monotonic()

while True:
    d = days_until_christmas()
    if d != last_days:
        countdown_labels[0].text = str(d)
        last_days = d

    now = time.monotonic()
    hue = rainbowio.colorwheel(int(now * 5) & 0xFF)
    pulse = 0.25 + 0.75 * ((math.sin(now * 2.2) + 1) / 2)
    red = int(((hue >> 16) & 0xFF) * pulse)
    green = int(((hue >> 8) & 0xFF) * pulse)
    blue = int((hue & 0xFF) * pulse)
    text_color = (red << 16) | (green << 8) | blue
    for label in countdown_labels:
        label.color = text_color
    update_snow(now)

    if fade_direction == 0 and now - last_icon_change >= 2:
        select_icon(idx + 1)

    reading = button_up.value
    if reading != up_raw:
        up_raw = reading
        up_changed_at = now
    elif reading != up_stable and now - up_changed_at >= 0.04:
        up_stable = reading
        if not up_stable:
            select_icon(idx - 1)

    reading = button_down.value
    if reading != down_raw:
        down_raw = reading
        down_changed_at = now
    elif reading != down_stable and now - down_changed_at >= 0.04:
        down_stable = reading
        if not down_stable:
            select_icon(idx + 1)

    if serial.in_waiting > 0:
        data = serial.read(serial.in_waiting)
        if data:
            if b"\x04" in data:
                supervisor.reload()
            text = data.decode("utf-8").strip()
            try:
                num = int(text)
                if 0 <= num <= 15:
                    select_icon(num)
            except ValueError:
                if "n" in text.lower():
                    select_icon(idx + 1)

    update_fade(now)
    time.sleep(0.05)