import time
import microcontroller
import watchdog
from adafruit_matrixportal.matrixportal import MatrixPortal
from adafruit_imageload import ImageLoad
import board
import displayio

# Set up the watchdog: reset the board if the main loop stalls for too long
wdt = microcontroller.watchdog
wdt.timeout = 30  # seconds
wdt.mode = watchdog.WatchDogMode.RESET

# Initialize MatrixPortal
matrixportal = MatrixPortal(status_neopixel=board.NEOPIXEL)

# Get the display
display = matrixportal.display

# Create a group for the left side (spritesheet)
left_group = displayio.Group(x=0, y=0)

# Create a group for the right side (countdown)
right_group = displayio.Group(x=32, y=0)

# Load spritesheet (16 sprites, 4x4 grid)
try:
    image, palette = ImageLoad.load("xmasicons.png")
    # Create a TileGrid with 1x1 visible tiles, 32x32 pixel tiles
    # The spritesheet is 128x128 (4x4 sprites of 32x32 each)
    tile_grid = displayio.TileGrid(
        image,
        pixel_shader=palette,
        width=1,
        height=1,
        tile_width=32,
        tile_height=32,
    )
    left_group.append(tile_grid)
    print("✅ Spritesheet loaded (16 sprites)")
except Exception as e:
    print(f"❌ Error loading spritesheet: {e}")
    tile_grid = None

# Add the groups to the main display
display.root_group.append(left_group)
display.root_group.append(right_group)

# Add countdown text to the right side
countdown_text = matrixportal.add_text(
    text_font="lib/font_free_mono_12/font.pcf",
    text_position=(32 + 16, 16),
    text_anchor_point=(0.5, 0.5),
    text_color=0xFF0000,
    text_scale=2,
    scrolling=False,
)

# Function to calculate days until December 24th
def days_until_christmas():
    now = time.localtime()
    current_year = now.tm_year
    
    # Create a time tuple for December 24th of current year
    christmas = time.mktime((current_year, 12, 24, 0, 0, 0, 0, 0, -1))
    now_seconds = time.mktime(now)
    
    # Calculate days
    days_left = (christmas - now_seconds) // 86400  # 86400 seconds in a day
    
    # If Christmas has passed, calculate for next year
    if days_left < 0:
        christmas = time.mktime((current_year + 1, 12, 24, 0, 0, 0, 0, 0, -1))
        days_left = (christmas - now_seconds) // 86400
    
    return days_left

# Main loop
print("🎄 Advent Calendar Display Started")
print(f"Days until Christmas: {days_until_christmas()}")

sprite_index = 0
sprite_timer = 0
sprite_interval = 10  # Change sprite every 10 seconds

while True:
    wdt.feed()
    try:
        days = days_until_christmas()
        
        # Update the countdown display
        matrixportal.set_text(str(days), countdown_text)
        
        # Cycle through sprites every 10 seconds
        sprite_timer += 1
        if sprite_timer >= sprite_interval:
            sprite_timer = 0
            sprite_index = (sprite_index + 1) % 16
            
            if tile_grid is not None:
                # Set the tile index (0-15 for 4x4 grid)
                tile_grid[0, 0] = sprite_index
                print(f"Sprite: {sprite_index + 1}/16")
        
        # Update every 1 second
        time.sleep(1)
        
    except Exception as e:
        print(f"Loop error: {e}")
        time.sleep(1)
