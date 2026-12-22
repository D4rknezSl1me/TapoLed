from __future__ import annotations

import tkinter as tk
from tkinter import colorchooser, ttk

from tapoled.config import Config
from tapoled.controller import LedController, Rgb

PRESETS: list[tuple[str, Rgb]] = [
    ("Warm", (255, 170, 90)),
    ("Red", (255, 40, 40)),
    ("Green", (40, 220, 90)),
    ("Blue", (40, 120, 255)),
    ("Purple", (170, 60, 255)),
    ("White", (255, 255, 255)),
]


def _hex(rgb: Rgb) -> str:
    return "#%02x%02x%02x" % rgb


def _contrast(rgb: Rgb) -> str:
    """Pick black or white text so a label stays readable on a colored button."""
    luma = 0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2]
    return "#000000" if luma > 140 else "#ffffff"


class App(tk.Tk):
    def __init__(self, config: Config) -> None:
        super().__init__()
        self.title("TapoLed")
        self.resizable(False, False)
        self.configure(padx=16, pady=14)
        self.minsize(320, 1)

        self.status_var = tk.StringVar(value="Starting…")
        self.bright_var = tk.IntVar(value=config.brightness)
        self.sync_var = tk.BooleanVar(value=False)
        self.current_rgb: Rgb = (255, 255, 255)

        self.controller = LedController(
            config,
            on_status=self._status_from_thread,
            on_color=self._color_from_thread,
            on_brightness=self._brightness_from_thread,
        )

        self._build()
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.controller.connect()

    # -- layout ---------------------------------------------------------
    def _build(self) -> None:
        header = ttk.Frame(self)
        header.pack(fill="x")
        ttk.Label(header, text="TapoLed", font=("Segoe UI", 16, "bold")).pack(side="left")
        self.swatch = tk.Label(header, width=8, height=2, relief="groove", bd=2)
        self.swatch.pack(side="right")
        self._paint_swatch(self.current_rgb)

        power = ttk.Frame(self)
        power.pack(fill="x", pady=(14, 0))
        ttk.Button(power, text="On", command=self.controller.turn_on).pack(
            side="left", expand=True, fill="x", padx=(0, 4)
        )
        ttk.Button(power, text="Off", command=self._off).pack(
            side="left", expand=True, fill="x", padx=(4, 0)
        )

        ttk.Checkbutton(
            self,
            text="Sync to Windows accent color",
            variable=self.sync_var,
            command=self._toggle_sync,
        ).pack(fill="x", pady=(12, 0))

        ttk.Button(self, text="Pick a color…", command=self._pick_color).pack(
            fill="x", pady=(10, 0)
        )

        presets = ttk.Frame(self)
        presets.pack(fill="x", pady=(10, 0))
        for i, (name, rgb) in enumerate(PRESETS):
            tk.Button(
                presets,
                text=name,
                bg=_hex(rgb),
                fg=_contrast(rgb),
                activebackground=_hex(rgb),
                relief="flat",
                command=lambda c=rgb: self._manual_color(c),
            ).grid(row=i // 3, column=i % 3, sticky="we", padx=2, pady=2)
        for col in range(3):
            presets.columnconfigure(col, weight=1)

        bar = ttk.Frame(self)
        bar.pack(fill="x", pady=(14, 0))
        ttk.Label(bar, text="Brightness").pack(side="left")
        ttk.Label(bar, textvariable=self.bright_var).pack(side="right")
        self.scale = ttk.Scale(self, from_=1, to=100, command=self._on_scale)
        self.scale.set(self.bright_var.get())
        self.scale.pack(fill="x")
        self.scale.bind("<ButtonRelease-1>", self._apply_brightness)

        ttk.Separator(self).pack(fill="x", pady=(14, 6))
        ttk.Label(self, textvariable=self.status_var, foreground="#777").pack(fill="x")

    # -- actions --------------------------------------------------------
    def _toggle_sync(self) -> None:
        if self.sync_var.get():
            self.controller.start_sync()
        else:
            self.controller.stop_sync()

    def _stop_syncing(self) -> None:
        """Flip the toggle off and halt the sync loop (used by manual actions)."""
        if self.sync_var.get():
            self.sync_var.set(False)
        self.controller.stop_sync()

    def _manual_color(self, rgb: Rgb) -> None:
        self._stop_syncing()
        self.controller.set_color(rgb)

    def _pick_color(self) -> None:
        rgb, _ = colorchooser.askcolor(color=_hex(self.current_rgb), title="Pick a color")
        if rgb:
            self._manual_color(tuple(int(c) for c in rgb))

    def _off(self) -> None:
        self._stop_syncing()
        self.controller.turn_off()

    def _on_scale(self, value: str) -> None:
        self.bright_var.set(int(float(value)))

    def _apply_brightness(self, _event: object) -> None:
        self.controller.set_brightness(int(self.scale.get()))

    # -- swatch / callbacks (invoked from the worker thread) ------------
    def _paint_swatch(self, rgb: Rgb) -> None:
        self.swatch.configure(bg=_hex(rgb))

    def _color_from_thread(self, rgb: Rgb) -> None:
        self.current_rgb = rgb
        self.after(0, lambda: self._paint_swatch(rgb))

    def _status_from_thread(self, msg: str) -> None:
        self.after(0, lambda: self.status_var.set(msg))

    def _brightness_from_thread(self, value: int) -> None:
        def apply() -> None:
            self.bright_var.set(value)
            self.scale.set(value)

        self.after(0, apply)

    def _on_close(self) -> None:
        self.controller.shutdown()
        self.destroy()


def main() -> None:
    try:
        config = Config.load()
    except SystemExit as exc:
        root = tk.Tk()
        root.withdraw()
        from tkinter import messagebox

        messagebox.showerror("TapoLed", str(exc))
        root.destroy()
        return
    App(config).mainloop()


if __name__ == "__main__":
    main()
