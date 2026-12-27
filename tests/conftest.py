"""Shared fixtures for the Ubibot tests."""

from __future__ import annotations

import copy
import json
import re
from typing import Any

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.ubibot.const import DOMAIN

CHANNEL = "12345"
API_KEY = "secret-account-key"
SERIAL = "SERIAL-ABC-WS1"
API_URL = re.compile(r"https://api\.ubibot\.io/channels/.*")

# Shaped like a real response, which carries `last_values` as a JSON string.
_CHANNEL_DATA: dict[str, Any] = {
    "channel_id": CHANNEL,
    "name": "Living room of Jane",
    "full_serial": SERIAL,
    "product_id": "ubibot-ws1",
    "mac_address": "AA:BB:CC:DD:EE:FF",
    "last_ip": "203.0.113.7",
    "latitude": "51.5",
    "longitude": "-0.12",
    "net": "1",
    "last_entry_date": "2026-12-27T10:00:00Z",
    "field1": "Temperature",
}
BASE_VALUES = {
    "field1": {"value": "21.5", "created_at": "2026-12-27T10:00:00Z"},
    "field2": {"value": 48, "created_at": "2026-12-27T10:00:00Z"},
    "field3": {"value": "120.25", "created_at": "2026-12-27T10:00:00Z"},
    "field5": {"value": "-67", "created_at": "2026-12-27T10:00:00Z"},
}
VOLTAGE_VALUES = {"field4": {"value": 5, "created_at": "2026-12-27T10:00:00Z"}}
PROBE_VALUES = {
    "field9": {"value": "4.5", "created_at": "2026-12-27T10:00:00Z"},
    "field10": {"value": "80", "created_at": "2026-12-27T10:00:00Z"},
}


def make_payload(values: dict[str, Any] | None = None, **channel: Any) -> dict:
    """Build a successful API response."""
    data = copy.deepcopy(_CHANNEL_DATA) | channel
    data["last_values"] = json.dumps(BASE_VALUES if values is None else values)
    return {"result": "success", "channel": data}


def mock_api(aioclient_mock: AiohttpClientMocker, **kwargs: Any) -> None:
    """Replace every mocked API response with this one."""
    aioclient_mock.clear_requests()
    aioclient_mock.get(API_URL, **kwargs)


def error_response(status: int, code: str) -> dict[str, Any]:
    """Build the response Ubibot sends for an error."""
    return {
        "status": status,
        "json": {"result": "error", "errorCode": code, "desp": "details"},
    }


@pytest.fixture(autouse=True)
def _custom_integrations(enable_custom_integrations: None) -> None:
    """Let Home Assistant load the integration."""


@pytest.fixture
def entry(hass) -> MockConfigEntry:
    """Return a config entry as version 0.5.x stored it."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        title=f"Ubibot Channel {CHANNEL}",
        unique_id=CHANNEL,
        data={"api_key": API_KEY, "channel": CHANNEL, "scan_interval": 300},
    )
    entry.add_to_hass(hass)
    return entry
