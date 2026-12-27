"""Diagnostics for the Ubibot integration.

Channel fields are allow-listed: the payload also holds the serial, IP, MAC and
location of the device, and Ubibot can add fields at any time.
"""

from __future__ import annotations

import re
from typing import Any

from homeassistant.const import CONF_SCAN_INTERVAL
from homeassistant.core import HomeAssistant

from .const import DEFAULT_SCAN_INTERVAL
from .coordinator import UbibotConfigEntry

_CHANNEL_KEYS = ("product_id", "net", "last_entry_date")
_FIELD_KEY = re.compile(r"field\d+")


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: UbibotConfigEntry
) -> dict[str, Any]:
    """Return diagnostics for a config entry."""
    coordinator = entry.runtime_data
    channel = coordinator.channel_data
    # Error messages contain the channel ID, so only the type is reported.
    error = coordinator.last_exception

    return {
        "scan_interval": entry.data.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
        "last_update_success": coordinator.last_update_success,
        "last_error_type": type(error).__name__ if error else None,
        "channel": {key: channel.get(key) for key in _CHANNEL_KEYS},
        "field_labels": {
            key: value for key, value in channel.items() if _FIELD_KEY.fullmatch(key)
        },
        "last_values": {
            key: {"value": value.get("value"), "created_at": value.get("created_at")}
            for key, value in channel["last_values"].items()
            if _FIELD_KEY.fullmatch(key) and isinstance(value, dict)
        },
    }
