# TapoLed

Control a TP-Link **Tapo L900** LED strip from your PC. The first feature is
syncing the strip to your **Windows accent color**; it's built to grow into
screen-ambient, audio-reactive, and notification effects.

Control is **local** over your LAN — after an encrypted handshake (KLAP) with
the strip, commands go straight to its IP. Your Tapo account credentials are
only used to establish that session. Built on the
[`tapo`](https://github.com/mihai-dinculescu/tapo) library.

> The L900 is a **single-zone** strip: the whole run shows one color at a time
> (the L920/L930 are the per-LED models). That's a perfect fit for "match my
> accent color"; time-based animations pulse the whole strip rather than
> individual LEDs.

## Setup

```powershell
# From the project root
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Configure credentials
copy .env.example .env   # then edit .env
```

Fill in `.env` with your Tapo account email/password and the strip's LAN IP
(find it in your router's client list; set a DHCP reservation so it stays put).

## The app

Double-click **`TapoLed.bat`** (or run `.\.venv\Scripts\python.exe -m tapoled gui`).
The window gives you on/off, a **"Sync to Windows accent color"** toggle, a
**color picker** and preset swatches (choosing any color stops the sync), and a
brightness slider. All device I/O runs on a background thread so the UI never
freezes.

## Command line

```powershell
.\.venv\Scripts\python.exe -m tapoled connect       # verify + print device info
.\.venv\Scripts\python.exe -m tapoled on
.\.venv\Scripts\python.exe -m tapoled off
.\.venv\Scripts\python.exe -m tapoled color ff8800  # any hex color
.\.venv\Scripts\python.exe -m tapoled sync-accent    # match the accent; Ctrl+C to stop
```

Note: in PowerShell, `#` starts a comment — write hex colors without the hash
(`color ff8800`) or quote them (`color "#ff8800"`).

## How it's laid out

| File | Purpose |
| --- | --- |
| `tapoled/config.py` | Loads credentials/settings from `.env`. |
| `tapoled/device.py` | Connects and returns the L900 handler. |
| `tapoled/accent.py` | Reads the Windows accent color (WinRT, with a registry fallback) and converts RGB → hue/saturation. |
| `tapoled/controller.py` | Runs all strip I/O on a background asyncio loop; the app's engine. |
| `tapoled/gui.py` | The Tkinter desktop app. |
| `tapoled/cli.py` | Command-line entry point (`connect`, `on`, `off`, `color`, `sync-accent`, `gui`). |

## Roadmap ideas

- **Screen ambient** — sample the dominant screen color (`dxcam`) and push it.
- **Audio reactive** — WASAPI loopback + FFT, pulse brightness/hue to the beat.
- **Notifications** — flash colors for CI, email, timers, or server-down alerts.
- **Circadian** — warm at night, cool in the morning; sunrise alarm.
- **Tray app / hotkeys / tiny REST API** for quick control.
