from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()

_REQUIRED = ("TAPO_USERNAME", "TAPO_PASSWORD", "IP_ADDRESS")


@dataclass
class Config:
    """Runtime configuration, loaded from environment / a local .env file."""

    username: str
    password: str
    ip_address: str
    brightness: int = 100
    poll_seconds: float = 2.0

    @classmethod
    def load(cls) -> "Config":
        missing = [name for name in _REQUIRED if not os.getenv(name)]
        if missing:
            raise SystemExit(
                "Missing required settings: "
                + ", ".join(missing)
                + ".\nCopy .env.example to .env and fill it in."
            )
        return cls(
            username=os.environ["TAPO_USERNAME"],
            password=os.environ["TAPO_PASSWORD"],
            ip_address=os.environ["IP_ADDRESS"],
            brightness=int(os.getenv("TAPOLED_BRIGHTNESS", "100")),
            poll_seconds=float(os.getenv("TAPOLED_POLL_SECONDS", "2")),
        )
