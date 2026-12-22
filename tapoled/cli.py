from __future__ import annotations

import argparse
import asyncio

from tapoled.accent import get_accent_rgb, rgb_to_hue_sat
from tapoled.config import Config
from tapoled.device import connect


def _parse_hex(value: str) -> tuple[int, int, int]:
    raw = value.lstrip("#")
    if len(raw) != 6:
        raise SystemExit(f"Invalid hex color: {value!r} (expected e.g. #ff8800)")
    return int(raw[0:2], 16), int(raw[2:4], 16), int(raw[4:6], 16)


async def cmd_connect(config: Config) -> None:
    device = await connect(config)
    info = await device.get_device_info()
    print(f"Connected to L900 at {config.ip_address}.")
    print(info.to_dict())


async def cmd_on(config: Config) -> None:
    device = await connect(config)
    await device.on()
    print("On.")


async def cmd_off(config: Config) -> None:
    device = await connect(config)
    await device.off()
    print("Off.")


async def cmd_color(config: Config, value: str) -> None:
    red, green, blue = _parse_hex(value)
    hue, sat = rgb_to_hue_sat(red, green, blue)
    device = await connect(config)
    await device.on()
    await device.set_brightness(config.brightness)
    await device.set_hue_saturation(hue, sat)
    print(f"Set #{value.lstrip('#')} -> hue {hue}, sat {sat}, brightness {config.brightness}.")


async def cmd_sync_accent(config: Config) -> None:
    device = await connect(config)
    await device.on()
    print(
        f"Matching the Windows accent color every {config.poll_seconds}s. "
        "Press Ctrl+C to stop."
    )
    last: tuple[int, int, int] | None = None
    while True:
        rgb = get_accent_rgb()
        if rgb != last:
            hue, sat = rgb_to_hue_sat(*rgb)
            await device.set_brightness(config.brightness)
            await device.set_hue_saturation(hue, sat)
            print(f"Accent {rgb} -> hue {hue}, sat {sat}")
            last = rgb
        await asyncio.sleep(config.poll_seconds)


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="tapoled",
        description="Control a Tapo L900 LED strip from your PC.",
    )
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("connect", help="Test the connection and print device info.")
    sub.add_parser("on", help="Turn the strip on.")
    sub.add_parser("off", help="Turn the strip off.")
    color = sub.add_parser("color", help="Set a hex color, e.g. tapoled color #ff8800.")
    color.add_argument("value", help="Hex color like #ff8800 or ff8800.")
    sub.add_parser("sync-accent", help="Continuously match the Windows accent color.")
    sub.add_parser("gui", help="Open the desktop app.")

    args = parser.parse_args()

    if args.command == "gui":
        from tapoled.gui import main as gui_main

        gui_main()
        return

    config = Config.load()

    handlers = {
        "connect": lambda: cmd_connect(config),
        "on": lambda: cmd_on(config),
        "off": lambda: cmd_off(config),
        "color": lambda: cmd_color(config, args.value),
        "sync-accent": lambda: cmd_sync_accent(config),
    }

    try:
        asyncio.run(handlers[args.command]())
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
