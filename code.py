import math
import os
import random
import socketpool
import time
import wifi
import adafruit_ntp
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

TIMEZONE = os.getenv("TIMEZONE")
if TIMEZONE != "Europe/Stockholm":
    raise ValueError('Set TIMEZONE = "Europe/Stockholm" in settings.toml')


def format_clock(clock):
    return "{:04d}-{:02d}-{:02d} {:02d}:{:02d}:{:02d}".format(
        clock.tm_year,
        clock.tm_mon,
        clock.tm_mday,
        clock.tm_hour,
        clock.tm_min,
        clock.tm_sec,
    )


def last_sunday_of_month(year, month):
    century = year // 100
    year_in_century = year % 100
    weekday = (
        31
        + 13 * (month + 1) // 5
        + year_in_century
        + year_in_century // 4
        + century // 4
        + 5 * century
    ) % 7
    return 31 - ((weekday + 6) % 7)


def is_stockholm_dst(utc_time):
    dst_starts = (3, last_sunday_of_month(utc_time.tm_year, 3), 1)
    dst_ends = (10, last_sunday_of_month(utc_time.tm_year, 10), 1)
    utc_clock = (utc_time.tm_mon, utc_time.tm_mday, utc_time.tm_hour)
    return dst_starts <= utc_clock < dst_ends


def stockholm_time(utc_time=None):
    if utc_time is None:
        utc_time = time.localtime()
    utc_seconds = time.mktime((
        utc_time.tm_year,
        utc_time.tm_mon,
        utc_time.tm_mday,
        utc_time.tm_hour,
        utc_time.tm_min,
        utc_time.tm_sec,
        utc_time.tm_wday,
        utc_time.tm_yday,
        0,
    ))
    offset = 2 * 3600 if is_stockholm_dst(utc_time) else 3600
    return time.localtime(utc_seconds + offset)


def sync_clock_from_ntp():
    ssid = os.getenv("CIRCUITPY_WIFI_SSID")
    password = os.getenv("CIRCUITPY_WIFI_PASSWORD")
    if not wifi.radio.connected:
        if not ssid or password is None:
            print("NTP sync skipped: Wi-Fi settings are missing")
            return False
        wifi.radio.connect(ssid, password, timeout=10)

    pool = socketpool.SocketPool(wifi.radio)
    ntp = adafruit_ntp.NTP(pool, tz_offset=0, socket_timeout=1)
    utc_time = ntp.datetime
    rtc.RTC().datetime = utc_time
    print("NTP time (UTC):", format_clock(utc_time))
    return True


print("RTC before NTP:", format_clock(time.localtime()))
try:
    sync_clock_from_ntp()
except (OSError, ArithmeticError) as error:
    print("NTP sync failed; retaining existing RTC:", error)
print("Countdown time (Europe/Stockholm):", format_clock(stockholm_time()))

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
blowing_source_bitmap = displayio.Bitmap(64, 32, 4)
blowing_bitmap = displayio.Bitmap(64, 32, 4)
blowing_previous_bitmap = displayio.Bitmap(64, 32, 1)
blowing_grid = displayio.TileGrid(
    blowing_bitmap,
    pixel_shader=snow_palette,
    x=64,
)
root_group.append(blowing_grid)
display.root_group = root_group

SNOW_PILE_LIMIT = 10
SNOW_BLOW_SPEED = 18
SNOW_BLOW_DURATION = 4.0
snow_piles = [[] for _ in range(64)]
rendered_snow_piles = [[] for _ in range(64)]
blowing_active = False
blowing_x = 0
original_palette = [palette[i] for i in range(len(palette))]
flakes = []
previous_flake_pixels = []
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
    now = stockholm_time()
    if (now.tm_mon, now.tm_mday) == (12, 24):
        return 0
    year = now.tm_year + ((now.tm_mon, now.tm_mday) > (12, 24))
    christmas = time.mktime((year, 12, 24, 0, 0, 0, 0, 0, 0))
    today = time.mktime((now.tm_year, now.tm_mon, now.tm_mday, 0, 0, 0, 0, 0, 0))
    return max(0, int((christmas - today) // 86400))


def settle_snow_piles():
    changed_columns = []
    while True:
        moved = False
        for column, pile in enumerate(snow_piles):
            for neighbor in (column - 1, column + 1):
                if 0 <= neighbor < 64 and len(pile) > len(snow_piles[neighbor]) + 2:
                    snow_piles[neighbor].append(pile.pop())
                    if column not in changed_columns:
                        changed_columns.append(column)
                    if neighbor not in changed_columns:
                        changed_columns.append(neighbor)
                    moved = True
                    break
        if not moved:
            return changed_columns


def draw_snow_pile_columns(columns):
    for column in columns:
        pile = snow_piles[column]
        rendered = rendered_snow_piles[column]
        pile_start = 32 - len(pile)
        rendered_start = 32 - len(rendered)
        for row in range(min(pile_start, rendered_start), 32):
            pile_offset = row - pile_start
            rendered_offset = row - rendered_start
            color = pile[pile_offset] if 0 <= pile_offset < len(pile) else 0
            old_color = rendered[rendered_offset] if 0 <= rendered_offset < len(rendered) else 0
            if color != old_color:
                snow_bitmap[column, row] = color
        rendered[:] = pile


def start_snow_blow():
    global blowing_active, blowing_x
    blowing_source_bitmap.fill(0)
    blowing_bitmap.fill(0)
    blowing_previous_bitmap.fill(0)
    for column, pile in enumerate(snow_piles):
        pile_start = 32 - len(pile)
        for offset, color in enumerate(pile):
            blowing_source_bitmap[column, pile_start + offset] = color
        pile.clear()
        rendered_snow_piles[column].clear()
    snow_bitmap.fill(0)
    blowing_x = 0
    blowing_grid.x = 0
    blowing_active = True


def update_snow_blow(delta):
    global blowing_active, blowing_x
    if not blowing_active:
        return

    blowing_x += delta
    for x in range(64):
        for y in range(32):
            if blowing_previous_bitmap[x, y]:
                blowing_bitmap[x, y] = 0
                blowing_previous_bitmap[x, y] = 0

    if blowing_x >= SNOW_BLOW_DURATION:
        blowing_active = False
        blowing_source_bitmap.fill(0)
        return

    drift = SNOW_BLOW_SPEED * blowing_x
    for source_x in range(64):
        vertical_flutter = math.sin(blowing_x * 3 + source_x * 0.25) * 0.6
        for source_y in range(32):
            color = blowing_source_bitmap[source_x, source_y]
            if color == 0:
                continue

            gust = (1 + math.sin(blowing_x * 3 + source_x * 0.18 + source_y * 0.3)) * 0.4
            x = int(round(source_x - drift - gust))
            y = int(round(source_y + vertical_flutter))
            if 0 <= x < 64 and 0 <= y < 32:
                blowing_bitmap[x, y] = color
                blowing_previous_bitmap[x, y] = 1


def update_snow(now):
    global last_snow_update
    delta = min(now - last_snow_update, 0.25)
    last_snow_update = now

    update_snow_blow(delta)

    for px, py in previous_flake_pixels:
        pile = snow_piles[px]
        pile_offset = py - (32 - len(pile))
        color = pile[pile_offset] if 0 <= pile_offset < len(pile) else 0
        snow_bitmap[px, py] = color
    previous_flake_pixels.clear()

    changed_columns = []
    current_flake_pixels = []
    for flake in flakes:
        previous_row = math.floor(flake[1])
        flake[1] += flake[2] * delta
        downward_steps = math.floor(flake[1]) - previous_row
        for _ in range(downward_steps):
            if random.random() < 0.20:
                flake[0] += random.choice((-1, 1))
        flake[0] %= 64

        x = int(round(flake[0])) % 64
        pattern = ((0, 0), (-1, 0), (1, 0), (0, -1), (0, 1)) if flake[4] else ((0, 0),)
        landing_row = 32
        for dx, dy in pattern:
            column = (x + dx) % 64
            surface_row = 31 - len(snow_piles[column])
            landing_row = min(landing_row, surface_row - dy)

        if flake[1] >= landing_row:
            for dx, _ in pattern:
                column = (x + dx) % 64
                snow_piles[column].append(flake[3])
                if column not in changed_columns:
                    changed_columns.append(column)
            flake[0] = random.random() * 64
            flake[1] = -2
            if any(len(pile) >= SNOW_PILE_LIMIT for pile in snow_piles):
                start_snow_blow()
            else:
                for column in settle_snow_piles():
                    if column not in changed_columns:
                        changed_columns.append(column)
            continue

        if flake[1] >= 32:
            flake[0] = random.random() * 64
            flake[1] = -2
            continue

        y = int(round(flake[1]))
        for dx, dy in pattern:
            px = (x + dx) % 64
            py = y + dy
            if 0 <= py < 32:
                current_flake_pixels.append((px, py, flake[3]))

    draw_snow_pile_columns(changed_columns)
    for px, py, color in current_flake_pixels:
        snow_bitmap[px, py] = color
        previous_flake_pixels.append((px, py))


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