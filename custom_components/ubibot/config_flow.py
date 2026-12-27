"""Config flow for Ubibot integration."""

from __future__ import annotations

import logging
from collections.abc import Mapping
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_API_KEY, CONF_SCAN_INTERVAL
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .api import (
    UbibotApiClient,
    UbibotApiError,
    UbibotAuthenticationError,
    UbibotChannelError,
)
from .const import CONF_CHANNEL, DEFAULT_SCAN_INTERVAL, DOMAIN, MIN_SCAN_INTERVAL

_LOGGER = logging.getLogger(__name__)

_KEY_SELECTOR = TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))
_SCAN_INTERVAL = vol.All(vol.Coerce(int), vol.Range(min=MIN_SCAN_INTERVAL))

STEP_USER_DATA_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_API_KEY): _KEY_SELECTOR,
        vol.Required(CONF_CHANNEL): str,
        vol.Optional(CONF_SCAN_INTERVAL, default=DEFAULT_SCAN_INTERVAL): _SCAN_INTERVAL,
    }
)
STEP_REAUTH_DATA_SCHEMA = vol.Schema({vol.Required(CONF_API_KEY): _KEY_SELECTOR})


class UbibotConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Ubibot."""

    VERSION = 1

    async def _async_validate(self, api_key: str, channel: str) -> dict[str, str]:
        """Fetch the channel once and return the form errors, if any."""
        client = UbibotApiClient(async_get_clientsession(self.hass), api_key, channel)
        try:
            await client.async_get_channel_data()
        except UbibotAuthenticationError:
            return {"base": "invalid_auth"}
        except UbibotChannelError:
            return {"base": "invalid_channel"}
        except UbibotApiError:
            return {"base": "cannot_connect"}
        except Exception:
            _LOGGER.exception("Unexpected exception")
            return {"base": "unknown"}
        return {}

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the initial step."""
        errors: dict[str, str] = {}

        if user_input is not None:
            api_key = user_input[CONF_API_KEY].strip()
            channel = user_input[CONF_CHANNEL].strip()

            await self.async_set_unique_id(channel)
            self._abort_if_unique_id_configured()

            errors = await self._async_validate(api_key, channel)
            if not errors:
                return self.async_create_entry(
                    title=f"Ubibot Channel {channel}",
                    data={
                        **user_input,
                        CONF_API_KEY: api_key,
                        CONF_CHANNEL: channel,
                    },
                )

        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(
                STEP_USER_DATA_SCHEMA, user_input
            ),
            errors=errors,
        )

    async def async_step_reauth(
        self, entry_data: Mapping[str, Any]
    ) -> ConfigFlowResult:
        """Start reauthentication after Ubibot rejected the account key."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for a new account key."""
        entry = self._get_reauth_entry()
        channel = entry.data[CONF_CHANNEL]
        errors: dict[str, str] = {}

        if user_input is not None:
            api_key = user_input[CONF_API_KEY].strip()
            errors = await self._async_validate(api_key, channel)
            if not errors:
                return self.async_update_reload_and_abort(
                    entry, data_updates={CONF_API_KEY: api_key}
                )

        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=STEP_REAUTH_DATA_SCHEMA,
            errors=errors,
            description_placeholders={"channel": channel},
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Change the account key or update interval of a channel."""
        entry = self._get_reconfigure_entry()
        channel = entry.data[CONF_CHANNEL]
        errors: dict[str, str] = {}

        if user_input is not None:
            # A blank key keeps the stored one, which is never shown in the form.
            api_key = (
                user_input.get(CONF_API_KEY, "").strip() or entry.data[CONF_API_KEY]
            )
            errors = await self._async_validate(api_key, channel)
            if not errors:
                return self.async_update_reload_and_abort(
                    entry,
                    data_updates={
                        CONF_API_KEY: api_key,
                        CONF_SCAN_INTERVAL: user_input[CONF_SCAN_INTERVAL],
                    },
                )

        interval = (user_input or entry.data).get(
            CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL
        )
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=vol.Schema(
                {
                    vol.Optional(CONF_API_KEY): _KEY_SELECTOR,
                    vol.Required(CONF_SCAN_INTERVAL, default=interval): _SCAN_INTERVAL,
                }
            ),
            errors=errors,
            description_placeholders={"channel": channel},
        )
