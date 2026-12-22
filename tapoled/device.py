from __future__ import annotations

from tapo import ApiClient

from tapoled.config import Config


async def connect(config: Config):
    """Authenticate and return a handler for the L900 strip.

    Control happens locally over the LAN after the KLAP handshake; the
    username/password are only used to establish the encrypted session.
    """
    client = ApiClient(config.username, config.password)
    return await client.l900(config.ip_address)
