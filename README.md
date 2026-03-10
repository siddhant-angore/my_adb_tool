# ADB Screenshot & Video Tool

A small CLI for capturing screenshots, recording video, and mirroring the screen from a connected Android device.

## Prerequisites

- **Python 3.12+**
- **ADB** — install via Android SDK platform-tools
- **scrcpy** — only needed for screen mirroring (`brew install scrcpy`)
- A connected Android device with USB debugging enabled

## Usage

```
uv run main.py
```

You'll get an interactive menu:

```
[1] Take Screenshot
[2] Record Video
[3] Start Screen Mirror
[4] Stop Screen Mirror
[5] Exit
```

Screenshots are saved to `assets/screenshots/`, videos to `assets/videos/`.
