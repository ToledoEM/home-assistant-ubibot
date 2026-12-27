"""Ubibot API client."""

from __future__ import annotations

import json
import logging
from typing import Any
from urllib.parse import quote

import aiohttp

_LOGGER = logging.getLogger(__name__)

_API_BASE_URL = "https://api.ubibot.io"
_REQUEST_TIMEOUT = aiohttp.ClientTimeout(total=10)

_ERROR_AUTH = "permission_denied_force_log_off"
_ERROR_CHANNEL = "invalid_channel_id"


class UbibotApiError(Exception):
    """Base Ubibot API error."""


class UbibotAuthenticationError(UbibotApiError):
    """Authentication failed for the Ubibot API."""


class UbibotChannelError(UbibotApiError):
    """The channel does not exist."""


class UbibotConnectionError(UbibotApiError):
    """Network or transport error while calling the Ubibot API."""


class UbibotResponseError(UbibotApiError):
    """Unexpected or invalid response from the Ubibot API."""


def _raise_for_api_error(status: int, payload: Any, channel: str) -> None:
    """Raise the matching exception if the API reported an error.

    Ubibot explains errors in the JSON body: `result` is "error" and `errorCode`
    holds the reason. Only a rejected key may count as an authentication error,
    because that asks the user for a new one.
    """
    body = payload if isinstance(payload, dict) else {}
    code = body.get("errorCode")
    if status < 400 and not code and body.get("result") != "error":
        return

    if code == _ERROR_AUTH or (status == 401 and not code):
        raise UbibotAuthenticationError(
            f"Ubibot authentication failed for channel {channel}"
        )
    if code == _ERROR_CHANNEL:
        raise UbibotChannelError(f"Ubibot channel {channel} is not valid")
    if code or status < 400:
        raise UbibotResponseError(
            f"Ubibot API returned an error for channel {channel}: {code or 'unknown'}"
        )
    raise UbibotConnectionError(
        f"Ubibot API HTTP error for channel {channel}: {status}"
    )


def _normalize_last_values(raw_last_values: Any) -> dict[str, Any]:
    """Normalize the Ubibot `last_values` field."""
    if raw_last_values is None:
        return {}

    if isinstance(raw_last_values, dict):
        return raw_last_values

    if isinstance(raw_last_values, str):
        if not raw_last_values.strip():
            return {}

        parsed = json.loads(raw_last_values)
        if isinstance(parsed, dict):
            return parsed

        raise UbibotResponseError("Ubibot last_values payload is not an object")

    raise UbibotResponseError("Ubibot last_values payload has unsupported type")


def normalize_channel_payload(payload: Any) -> dict[str, Any]:
    """Normalize a Ubibot channel payload for the integration."""
    if not isinstance(payload, dict):
        raise UbibotResponseError("Ubibot payload is not a JSON object")

    channel = payload.get("channel")
    if not isinstance(channel, dict):
        raise UbibotResponseError("Ubibot payload is missing channel data")

    normalized_payload = dict(payload)
    normalized_channel = dict(channel)
    normalized_channel["last_values"] = _normalize_last_values(
        channel.get("last_values")
    )
    normalized_payload["channel"] = normalized_channel
    return normalized_payload


class UbibotApiClient:
    """Async Ubibot API client."""

    def __init__(
        self, session: aiohttp.ClientSession, account_key: str, channel: str
    ) -> None:
        """Initialize the client."""
        self._session = session
        self._account_key = account_key
        self._channel = channel

    @property
    def channel(self) -> str:
        """Configured Ubibot channel id."""
        return self._channel

    async def async_get_channel_data(self) -> dict[str, Any]:
        """Fetch the latest channel payload."""
        url = f"{_API_BASE_URL}/channels/{quote(self._channel, safe='')}"

        try:
            async with self._session.get(
                url,
                params={"account_key": self._account_key},
                timeout=_REQUEST_TIMEOUT,
            ) as response:
                try:
                    payload = await response.json(content_type=None)
                except ValueError:
                    # Gateways answer errors with HTML; the status says enough.
                    if response.status < 400:
                        raise
                    payload = None

                _raise_for_api_error(response.status, payload, self._channel)
                return normalize_channel_payload(payload)

        except (TimeoutError, aiohttp.ClientError) as err:
            _LOGGER.debug(
                "Ubibot API connection error for channel %s: %s",
                self._channel,
                err,
            )
            raise UbibotConnectionError(
                f"Ubibot API connection error for channel {self._channel}"
            ) from err
        except (ValueError, TypeError, json.JSONDecodeError) as err:
            _LOGGER.debug(
                "Ubibot API invalid payload for channel %s: %s",
                self._channel,
                err,
            )
            raise UbibotResponseError(
                f"Ubibot API returned invalid payload for channel {self._channel}"
            ) from err
