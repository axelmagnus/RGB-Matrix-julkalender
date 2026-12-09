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
display.root_group = root_group

original_palette = [palette[i] for i in range(len(palette))]


def fade_palette(level):
    for i, color in enumerate(original_palette):
        red = ((color >> 16) & 0xFF) * level // 8
        green = ((color >> 8) & 0xFF) * level // 8
        blue = (color & 0xFF) * level // 8
        palette[i] = (red << 16) | (green << 8) | blue


def select_icon(new_idx):
    global idx, last_icon_change
    for level in range(8, -1, -1):
        fade_palette(level)
        time.sleep(0.05)
    idx = new_idx % 16
    tile_grid[0, 0] = idx
    for level in range(9):
        fade_palette(level)
        time.sleep(0.05)
    last_icon_change = time.monotonic()


def days_until_christmas():
    now = time.localtime()
    if (now.tm_mon, now.tm_mday) == (12, 24):
        return 0
    year = now.tm_year + ((now.tm_mon, now.tm_mday) > (12, 24))
    xmas = time.mktime((year, 12, 24, 0, 0, 0, 0, 0, -1))
    now_sec = time.mktime(now)
    return max(0, int((xmas - now_sec) // 86400))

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

while True:
    d = days_until_christmas()
    if d != last_days:
        countdown_labels[0].text = str(d)
        last_days = d

    now = time.monotonic()
    if now - last_icon_change >= 2:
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

    time.sleep(0.1)
