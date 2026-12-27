"""Tests for the Ubibot sensors."""

from __future__ import annotations

import pytest
from homeassistant.helpers import device_registry as dr, entity_registry as er

from custom_components.ubibot.const import DOMAIN

from .conftest import (
    BASE_VALUES,
    CHANNEL,
    PROBE_VALUES,
    SERIAL,
    error_response,
    make_payload,
    mock_api,
)


async def _setup(hass, entry) -> None:
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


def _state(hass, key):
    entity_id = er.async_get(hass).async_get_entity_id(
        "sensor", DOMAIN, f"{CHANNEL}_{key}"
    )
    return hass.states.get(entity_id) if entity_id else None


async def test_sensors(hass, aioclient_mock, entry) -> None:
    mock_api(aioclient_mock, json=make_payload(BASE_VALUES | PROBE_VALUES))
    await _setup(hass, entry)

    expected = {
        "temperature": ("21.5", "Temperature"),
        "humidity": ("48.0", "Humidity"),
        "lux": ("120.25", "Illuminance"),
        "wifi_rssi": ("-67", "Wi-Fi signal"),
        "temperature_ext": ("4.5", "External temperature"),
        "humidity_ext": ("80.0", "External humidity"),
        "last_sync": ("2026-12-27T10:00:00+00:00", "Last sync"),
    }
    for key, (value, name) in expected.items():
        state = _state(hass, key)
        assert state.state == value, key
        assert state.name == f"{SERIAL} {name}"

    entities = er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
    assert len(entities) == len(expected)
    device = dr.async_get(hass).async_get(entities[0].device_id)
    assert (device.name, device.model) == (SERIAL, "WS1")


async def test_probe_sensors_appear_when_attached(hass, aioclient_mock, entry) -> None:
    mock_api(aioclient_mock, json=make_payload())
    await _setup(hass, entry)
    assert _state(hass, "temperature_ext") is None
    assert _state(hass, "humidity_ext") is None

    mock_api(aioclient_mock, json=make_payload(BASE_VALUES | PROBE_VALUES))
    for _ in range(2):  # The second refresh must not add them again.
        await entry.runtime_data.async_refresh()
        await hass.async_block_till_done()
    assert _state(hass, "temperature_ext").state == "4.5"
    assert _state(hass, "humidity_ext").state == "80.0"

    # Detaching the probe leaves the entity without a value.
    mock_api(aioclient_mock, json=make_payload())
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert _state(hass, "temperature_ext").state == "unknown"


async def test_unavailable_when_api_fails(hass, aioclient_mock, entry) -> None:
    mock_api(aioclient_mock, json=make_payload())
    await _setup(hass, entry)
    mock_api(aioclient_mock, **error_response(400, "request_too_fast"))
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert _state(hass, "temperature").state == "unavailable"


@pytest.mark.parametrize("value", [None, "", "abc", True, [], "nan", "inf"])
async def test_bad_values_are_unknown(hass, aioclient_mock, entry, value) -> None:
    values = {"field1": {"value": value}, "field5": {"value": value}, "field2": 7}
    mock_api(aioclient_mock, json=make_payload(values, last_entry_date=value))
    await _setup(hass, entry)
    for key in ("temperature", "humidity", "lux", "wifi_rssi", "last_sync"):
        assert _state(hass, key).state == "unknown", key


async def test_works_without_serial(hass, aioclient_mock, entry) -> None:
    mock_api(aioclient_mock, json=make_payload(full_serial=None))
    await _setup(hass, entry)
    assert _state(hass, "temperature").state == "21.5"


async def test_upgrade_keeps_entity_ids(hass, aioclient_mock, entry) -> None:
    """Entities registered by 0.5.x keep their IDs, and so their history."""
    registry = er.async_get(hass)
    old_ids = {
        key: registry.async_get_or_create(
            "sensor",
            DOMAIN,
            f"{CHANNEL}_{key}",
            config_entry=entry,
            suggested_object_id=f"ubibot_{CHANNEL}_{key}",
        ).entity_id
        for key in (
            "temperature",
            "humidity",
            "lux",
            "wifi_rssi",
            "temperature_ext",
            "humidity_ext",
        )
    }
    mock_api(aioclient_mock, json=make_payload(BASE_VALUES | PROBE_VALUES))
    await _setup(hass, entry)

    for key, entity_id in old_ids.items():
        assert entity_id == f"sensor.ubibot_{CHANNEL}_{key}"
        assert _state(hass, key).entity_id == entity_id
        assert hass.states.get(entity_id).state not in ("unavailable", "unknown")
