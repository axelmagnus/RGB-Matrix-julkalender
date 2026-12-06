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

# Create a group for the left side (image)
left_group = displayio.Group(x=0, y=0)

# Create a group for the right side (countdown)
right_group = displayio.Group(x=32, y=0)

# Load and display the image on the left side (32x32)
try:
    image, palette = ImageLoad.load("xmasicons.png")
    image_sprite = displayio.TileGrid(image, pixel_shader=palette)
    left_group.append(image_sprite)
    print("✅ Image loaded successfully")
except Exception as e:
    print(f"❌ Error loading image: {e}")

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

while True:
    wdt.feed()
    try:
        days = days_until_christmas()
        
        # Update the countdown display
        matrixportal.set_text(str(days), countdown_text)
        
        # Update every 60 seconds
        time.sleep(1)
        
    except Exception as e:
        print(f"Loop error: {e}")
        time.sleep(1)
