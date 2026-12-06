# RGB Matrix Advent Calendar (Julkalender)

A CircuitPython project for the Adafruit MatrixPortal displaying Swedish TV text (SVT Text) news items with an advent calendar feature.

## Hardware

- Adafruit MatrixPortal M4
- 64x32 RGB LED Matrix

## Features

- Displays SVT Text news items (100-series) from texttv.nu API
- Scrolling text display with customizable speed
- Real-time clock display
- Weather information from OpenWeatherMap API
- Color-coded news items based on content type
- Advent calendar integration (planned)

## Setup

1. Install CircuitPython on your MatrixPortal
2. Copy all files to the `CIRCUITPY` drive
3. Configure WiFi credentials in `secrets.py`
4. Update OpenWeatherMap API key in `code.py`

## Configuration

- Modify `settings.toml` for location-specific settings
- Adjust scroll speed by changing `frame_delay` parameter in `scroll_text()`
- Update weather location in the API URL

## API Keys Required

- OpenWeatherMap API key (get from https://openweathermap.org/api)

## License

MIT
