"""Data update coordinator for the Ubibot integration."""

from __future__ import annotations

import logging
from datetime import timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_SCAN_INTERVAL
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import (
    DataUpdateCoordinator,
    UpdateFailed,
)

from .api import UbibotApiClient, UbibotApiError, UbibotAuthenticationError
from .const import DEFAULT_SCAN_INTERVAL, DOMAIN

_LOGGER = logging.getLogger(__name__)

type UbibotConfigEntry = ConfigEntry[UbibotCoordinator]


class UbibotCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Fetch the latest payload of one Ubibot channel."""

    config_entry: UbibotConfigEntry

    def __init__(
        self, hass: HomeAssistant, entry: UbibotConfigEntry, api: UbibotApiClient
    ) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN}_{entry.entry_id}",
            update_interval=timedelta(
                seconds=entry.data.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
            ),
        )
        self.api = api

    @property
    def channel_data(self) -> dict[str, Any]:
        """Return the channel object of the latest payload."""
        return self.data["channel"]

    async def _async_update_data(self) -> dict[str, Any]:
        """Fetch the channel payload."""
        try:
            return await self.api.async_get_channel_data()
        except UbibotAuthenticationError as err:
            raise ConfigEntryAuthFailed("Invalid Ubibot credentials") from err
        except UbibotApiError as err:
            raise UpdateFailed(str(err)) from err
