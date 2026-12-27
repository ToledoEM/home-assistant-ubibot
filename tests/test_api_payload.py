"""Tests for the Ubibot API client."""

from __future__ import annotations

import aiohttp
import pytest
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from custom_components.ubibot.api import (
    UbibotApiClient,
    UbibotAuthenticationError,
    UbibotChannelError,
    UbibotConnectionError,
    UbibotResponseError,
    normalize_channel_payload,
)

from .conftest import API_KEY, CHANNEL, error_response, make_payload, mock_api


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ('{"field1": {"value": "24.4"}}', {"field1": {"value": "24.4"}}),
        ({"field5": {"value": "-70"}}, {"field5": {"value": "-70"}}),
        (None, {}),
        (" ", {}),
    ],
)
def test_normalizes_last_values(raw, expected) -> None:
    payload = normalize_channel_payload({"channel": {"last_values": raw}})
    assert payload["channel"]["last_values"] == expected


@pytest.mark.parametrize(
    "payload",
    [
        [],
        {},
        {"channel": {"last_values": "[]"}},
        {"channel": {"last_values": 5}},
    ],
)
def test_rejects_unexpected_shapes(payload) -> None:
    with pytest.raises(UbibotResponseError):
        normalize_channel_payload(payload)


@pytest.mark.parametrize(
    ("response", "expected"),
    [
        (
            error_response(401, "permission_denied_force_log_off"),
            UbibotAuthenticationError,
        ),
        (
            error_response(200, "permission_denied_force_log_off"),
            UbibotAuthenticationError,
        ),
        ({"status": 401, "text": "<html>"}, UbibotAuthenticationError),
        (error_response(400, "invalid_channel_id"), UbibotChannelError),
        # Throttling must never ask the user for a new key.
        (error_response(403, "request_too_fast"), UbibotResponseError),
        (error_response(401, "over_limit"), UbibotResponseError),
        ({"json": {"result": "error"}}, UbibotResponseError),
        ({"status": 403, "text": "<html>"}, UbibotConnectionError),
        ({"status": 502, "text": "<html>"}, UbibotConnectionError),
        ({"text": "<html>"}, UbibotResponseError),
        ({"json": make_payload(last_values="x") | {"channel": 1}}, UbibotResponseError),
        (
            {"json": {"channel": {"last_values": "{bad json"}}},
            UbibotResponseError,
        ),
        ({"exc": TimeoutError()}, UbibotConnectionError),
        ({"exc": aiohttp.ClientError()}, UbibotConnectionError),
    ],
)
async def test_error_mapping(hass, aioclient_mock, response, expected) -> None:
    mock_api(aioclient_mock, **response)
    client = UbibotApiClient(async_get_clientsession(hass), API_KEY, CHANNEL)

    with pytest.raises(expected) as raised:
        await client.async_get_channel_data()

    assert type(raised.value) is expected
    assert API_KEY not in str(raised.value)
