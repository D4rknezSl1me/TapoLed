from __future__ import annotations

import asyncio
import threading
from typing import Callable, Optional

from tapoled.accent import get_accent_rgb, rgb_to_hue_sat
from tapoled.config import Config
from tapoled.device import connect

Rgb = tuple[int, int, int]


class LedController:
    """Drives the L900 on a background asyncio loop.

    All public methods are safe to call from the GUI (main) thread; the actual
    network I/O runs on a dedicated event loop in a worker thread, so the UI
    never blocks. Progress is reported through the optional callbacks, which are
    invoked from the worker thread — the GUI is responsible for marshalling back.
    """

    def __init__(
        self,
        config: Config,
        on_status: Optional[Callable[[str], None]] = None,
        on_color: Optional[Callable[[Rgb], None]] = None,
        on_brightness: Optional[Callable[[int], None]] = None,
    ) -> None:
        self.config = config
        self.brightness = config.brightness
        self._on_status = on_status or (lambda _msg: None)
        self._on_color = on_color or (lambda _rgb: None)
        self._on_brightness = on_brightness or (lambda _b: None)

        self._device = None
        self._sync_task: Optional[asyncio.Task] = None

        self._loop = asyncio.new_event_loop()
        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()

    # -- loop plumbing --------------------------------------------------
    def _run_loop(self) -> None:
        asyncio.set_event_loop(self._loop)
        self._loop.run_forever()

    def _spawn(self, coro) -> None:
        """Fire-and-forget a coroutine, surfacing any error via on_status."""

        async def wrapped():
            try:
                await coro
            except Exception as exc:  # noqa: BLE001 - report everything to the UI
                self._on_status(f"Error: {exc}")

        asyncio.run_coroutine_threadsafe(wrapped(), self._loop)

    async def _ensure_device(self):
        if self._device is None:
            self._on_status("Connecting…")
            self._device = await connect(self.config)
            await self._report_state()
            self._on_status(f"Connected · {self.config.ip_address}")
        return self._device

    async def _report_state(self) -> None:
        info = (await self._device.get_device_info()).to_dict()
        self.brightness = int(info.get("brightness", self.brightness))
        self._on_brightness(self.brightness)
        hue = int(info.get("hue", 0))
        sat = int(info.get("saturation", 0))
        self._on_color(_hue_sat_to_rgb(hue, sat))

    # -- public API -----------------------------------------------------
    def connect(self) -> None:
        self._spawn(self._ensure_device())

    def turn_on(self) -> None:
        self._spawn(self._turn_on())

    async def _turn_on(self):
        device = await self._ensure_device()
        await device.on()
        self._on_status("On")

    def turn_off(self) -> None:
        self.stop_sync()
        self._spawn(self._turn_off())

    async def _turn_off(self):
        device = await self._ensure_device()
        await device.off()
        self._on_status("Off")

    def set_color(self, rgb: Rgb) -> None:
        self._spawn(self._set_color(rgb))

    async def _set_color(self, rgb: Rgb):
        device = await self._ensure_device()
        hue, sat = rgb_to_hue_sat(*rgb)
        await device.on()
        await device.set_brightness(self.brightness)
        await device.set_hue_saturation(hue, sat)
        self._on_color(rgb)
        self._on_status(f"Color #{rgb[0]:02x}{rgb[1]:02x}{rgb[2]:02x}")

    def set_brightness(self, value: int) -> None:
        self.brightness = max(1, min(100, int(value)))
        self._spawn(self._set_brightness())

    async def _set_brightness(self):
        device = await self._ensure_device()
        await device.set_brightness(self.brightness)
        self._on_status(f"Brightness {self.brightness}%")

    # -- accent sync ----------------------------------------------------
    def start_sync(self) -> None:
        self._loop.call_soon_threadsafe(self._start_sync)

    def _start_sync(self) -> None:
        if self._sync_task is None or self._sync_task.done():
            self._sync_task = self._loop.create_task(self._sync_loop())

    def stop_sync(self) -> None:
        self._loop.call_soon_threadsafe(self._stop_sync)

    def _stop_sync(self) -> None:
        if self._sync_task and not self._sync_task.done():
            self._sync_task.cancel()
        self._sync_task = None

    async def _sync_loop(self):
        try:
            device = await self._ensure_device()
            await device.on()
            self._on_status("Syncing Windows accent…")
            last: Optional[Rgb] = None
            while True:
                rgb = get_accent_rgb()
                if rgb != last:
                    hue, sat = rgb_to_hue_sat(*rgb)
                    await device.set_brightness(self.brightness)
                    await device.set_hue_saturation(hue, sat)
                    self._on_color(rgb)
                    last = rgb
                await asyncio.sleep(self.config.poll_seconds)
        except asyncio.CancelledError:
            self._on_status("Sync stopped")
            raise
        except Exception as exc:  # noqa: BLE001
            self._on_status(f"Sync error: {exc}")

    def shutdown(self) -> None:
        self._loop.call_soon_threadsafe(self._loop.stop)


def _hue_sat_to_rgb(hue: int, sat: int) -> Rgb:
    import colorsys

    r, g, b = colorsys.hsv_to_rgb((hue % 360) / 360, sat / 100, 1.0)
    return (round(r * 255), round(g * 255), round(b * 255))
