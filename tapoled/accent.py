from __future__ import annotations

import colorsys


def get_accent_rgb() -> tuple[int, int, int]:
    """Return the current Windows accent color as (r, g, b) in 0-255.

    Prefers the WinRT UISettings API (exactly what the Windows UI uses) and
    falls back to the DWM registry value if the ``winsdk`` package is absent.
    """
    try:
        return _from_winsdk()
    except Exception:
        return _from_registry()


def _from_winsdk() -> tuple[int, int, int]:
    from winsdk.windows.ui.viewmanagement import UISettings, UIColorType

    color = UISettings().get_color_value(UIColorType.ACCENT)
    return (color.r, color.g, color.b)


def _from_registry() -> tuple[int, int, int]:
    import winreg

    # Try the canonical accent value first (updated whenever the accent changes),
    # then the DWM title-bar accent, which can be stale if that option is off.
    candidates = (
        (r"Software\Microsoft\Windows\CurrentVersion\Explorer\Accent", "AccentColorMenu"),
        (r"Software\Microsoft\Windows\DWM", "AccentColor"),
    )
    for path, name in candidates:
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path) as key:
                raw, _ = winreg.QueryValueEx(key, name)
        except OSError:
            continue
        # Stored as a 0xAABBGGRR DWORD.
        return (raw & 0xFF, (raw >> 8) & 0xFF, (raw >> 16) & 0xFF)

    raise RuntimeError("Could not read the Windows accent color from the registry.")


def rgb_to_hue_sat(red: int, green: int, blue: int) -> tuple[int, int]:
    """Convert an RGB triple to the (hue 0-360, saturation 0-100) the L900 wants."""
    hue, sat, _ = colorsys.rgb_to_hsv(red / 255, green / 255, blue / 255)
    return round(hue * 360), round(sat * 100)
