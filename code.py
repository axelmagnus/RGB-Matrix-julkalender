import time
import re
import microcontroller
import watchdog
from adafruit_matrixportal.matrixportal import MatrixPortal
import board
import random

# Set up the watchdog: reset the board if the main loop stalls for too long
wdt = microcontroller.watchdog
wdt.timeout = 30  # seconds
wdt.mode = watchdog.WatchDogMode.RESET

# Initialize MatrixPortal
matrixportal = MatrixPortal(status_neopixel=board.NEOPIXEL)

# Add text labels
matrixportal.add_text(  # Header text
    text_font="lib/font_free_mono_12/font.pcf",
    text_position=(0, 1),
    text_anchor_point=(0, 1),
    scrolling=False,
)
matrixportal.add_text(  # Scrolling text
    text_font="lib/font_free_sans_12/font.pcf",
    text_position=(0, 1),
    text_anchor_point=(0, 0),
    scrolling=True,
)
matrixportal.add_text(  # weather text
    text_font="lib/font_free_sans_12/font.pcf",
    text_position=(0, 15),
    text_anchor_point=(0, 0),
    scrolling=False,
)
# Set up the texttv URL
texttv_url = "https://texttv.nu/api/get/100?includePlainTextContent=1"

# Function to set text color based on the number
def set_text_color_based_on_number(text, index):
    # Manually check for three-digit numbers
    words = text.split()
    for word in words:
        if word.isdigit() and len(word) == 3:
            number = int(word)
            if number >= 130:
                matrixportal.set_text_color(0xFFFF00, index)  # Yellow
            else:
                matrixportal.set_text_color(0x008080, index)  # Teal
            return
    matrixportal.set_text_color(0xFFFFFF, index)  # Default to white if no number is found

list_of_items = []
# Get the texttv data
def get_texttv_data():
    wdt.feed()
    try:
        texttv_response = matrixportal.network.fetch(texttv_url)
        texttv_data = texttv_response.json()
        content = texttv_data[0]["content_plain"][0]
        #print("response", content)

        # Remove everything up to and including the year
        remaining_text = re.sub(r'.*?20[2-3]\d', '', content, 1)

        # Step 2: Manually split remaining content by three-digit numbers
        segments = []
        current_segment = []
        temp_segment = ""

        # Loop over each character to manually detect where to split based on three-digit numbers
        for char in remaining_text:
            temp_segment += char

            # Detect when a three-digit number is found
            if len(temp_segment) >= 3 and temp_segment[-3:].isdigit():
                if temp_segment[-3:] == "000":
                    continue  # Skip splitting at "000"
                # Check if it's a three-digit number (with optional 'f')
                if temp_segment[-3:].isdigit() or (len(temp_segment) >= 4 and temp_segment[-4] == 'f' and temp_segment[-3:].isdigit()):
                    if current_segment:
                        segments.append(' '.join(current_segment).strip())
                    current_segment = [temp_segment.strip()]
                    temp_segment = ""
            elif char == "\n":
                # Avoid splitting on newlines or other unwanted characters
                continue

        if temp_segment.strip():
            current_segment.append(temp_segment.strip())

        if current_segment:
            segments.append(' '.join(current_segment).strip())

        # Step 3: Remove everything after "Inrikes", "Utrikes", or "Innehåll"
        cleaned_segments = []
        for seg in segments:
            if "Inrikes" in seg or "Utrikes" in seg or "Innehåll" in seg:
                break
            # Normalize spaces
            words = seg.split()
            cleaned_words = []
            for word in words:
                cleaned_words.append(word)
            cleaned_segment = ' '.join(cleaned_words).replace(" - ", " ").strip()
            cleaned_segments.append(cleaned_segment)

        # Final result list
        result_list = cleaned_segments
        print("reslist", result_list)

    except Exception as e:
        print("Error:", e)
        result_list = ["Pauliskolan", "Teknikprogrammet", "Error fetching data "+str(e)]
    return result_list
def get_weather():
    wdt.feed()
    try:
        weather_data = matrixportal.network.fetch_data(
            "http://api.openweathermap.org/data/2.5/forecast?q=Malmo, SE&appid=4acdd2457856e1ef6c064f1e928ea71e&cnt=8", json_path=[]) #3 hour forecasts this is cnt*3=24 h
        #print(weather_data[0])

        hi = max([item['main']['temp'] for item in weather_data[0]['list']])-273.15
        lo = min([item['main']['temp'] for item in weather_data[0]['list']])-273.15

        icon_name = weather_data[0]["list"][0]["weather"][0]["icon"]
        return ( "%.0f\u00b0C" % (float(weather_data[0]['list'][0]['main']['temp'])-273.15) + " " + weather_data[0]['list'][0]['weather'][0]['main'],"H: %.0f\u00b0 L: %.0f\u00b0" % (hi,lo))
    except Exception as e:
        print("Weather error:", e)
        return ("Weather N/A", "H: - L: -")


list_of_items=get_texttv_data()
weatherlist=get_weather()
print("list of items", list_of_items)
print("weatherlist", weatherlist)
weatheroption=0 #start showing the first weather option
# Fetch and set the local time
matrixportal.get_local_time()
last_update_time = time.monotonic()
current_index = 0

while True:
    wdt.feed()
    try:
        # Set a random color for the header text
        now= time.localtime()
        random_color = random.randint(0, 0xFFFFFF)
        matrixportal.set_text_color(random_color, 0)
        matrixportal.set_text_color(random_color, 2)
        header_text = f"{now.tm_hour:02d}:{now.tm_min:02d} {now.tm_mday}{'a' if now.tm_mday in [1, 2, 21, 22] else 'e'}"
        matrixportal.set_text(header_text, 0)

        # Scroll the non-header text
        matrixportal.set_text(list_of_items[current_index], 1)
        set_text_color_based_on_number(list_of_items[current_index], 1)
        matrixportal.scroll_text(frame_delay=0.05)
        current_index += 1
        if current_index >= len(list_of_items):
            current_index = 0  # Reset to the first item

        matrixportal.set_text(weatherlist[weatheroption%2], 2)
        weatheroption += 1
        # Update the scrolling text after it has scrolled through completely
        current_time = time.monotonic()
        print("time", current_time - last_update_time)
        if current_time - last_update_time > 600: #update texttv and weather every 10 minutes
            list_of_items=get_texttv_data()
            current_index = 0
            weatherlist=get_weather()#update weather
            last_update_time = current_time
    except Exception as e:
        # Recoverable errors are logged here; true lock-ups are caught by the watchdog reset
        print("Loop error:", e)

"""
reslist ['Låga födelsetal oroar Kristersson (M) Flaggade för fler åtgärder i jultalet 106', 'Tel Aviv attackerades 16 personer skadade 130', 'Uppgifter efter bildådet i Magdeburg: "Saudiarabien varnade för 50-åringen" 133', '-135', 'Fattig jul för allt fler svenskar 107']
Retrieving data...Reply is OK!
list of items ['Låga födelsetal oroar Kristersson (M) Flaggade för fler åtgärder i jultalet 106', 'Tel Aviv attackerades 16 personer skadade 130', 'Uppgifter efter bildådet i Magdeburg: "Saudiarabien varnade för 50-åringen" 133', '-135', 'Fattig jul för allt fler svenskar 107']


response 100 SVT Text lördag 21 dec 2024      
                                        
                                        
                                        
                                        
                                        
  Låga födelsetal oroar Kristersson (M) 
                                        
  Flaggade för fler åtgärder i jultalet 
                   106                  
                                        
          Tel Aviv attackerades         
          - 16 personer skadade         
                   130                  
                                        
  Uppgifter efter bildådet i Magdeburg: 
  "Saudiarabien varnade för 50-åringen" 
                                        
                 133-135                
                                        
  Fattig jul för allt fler svenskar 107 
                                        
    Inrikes 101 Utrikes 104 Innehåll 700

    

response ['100 SVT Text lördag 21 dec 2024      \n                                        \n                                        \n                                        \n                                        \n                                        \n  Låga födelsetal oroar Kristersson (M) \n                                        \n  Flaggade för fler åtgärder i jultalet \n                   106                  \n                                        \n          Tel Aviv attackerades         \n          - 16 personer skadade         \n                   130                  \n                                        \n  Uppgifter efter bildådet i Magdeburg: \n  "Saudiarabien varnade för 50-åringen" \n                                        \n                 133-135                \n                                        \n  Fattig jul för allt fler svenskar 107 \n                                        \n    Inrikes 101 Utrikes 104 Innehåll 700']    
"""