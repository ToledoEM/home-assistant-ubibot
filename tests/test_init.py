"""Tests for setup, unload and diagnostics."""

from __future__ import annotations

import json
from datetime import timedelta

import pytest
from homeassistant.config_entries import SOURCE_REAUTH, ConfigEntryState

from custom_components.ubibot.diagnostics import async_get_config_entry_diagnostics

from .conftest import (
    API_KEY,
    BASE_VALUES,
    CHANNEL,
    SERIAL,
    error_response,
    make_payload,
    mock_api,
)


async def test_setup_and_unload(hass, aioclient_mock, entry) -> None:
    mock_api(aioclient_mock, json=make_payload())
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED
    assert entry.runtime_data.update_interval == timedelta(seconds=300)

    assert await hass.config_entries.async_unload(entry.entry_id)
    assert entry.state is ConfigEntryState.NOT_LOADED


@pytest.mark.parametrize(
    ("code", "state", "reauth_flows"),
    [
        ("permission_denied_force_log_off", ConfigEntryState.SETUP_ERROR, 1),
        ("request_too_fast", ConfigEntryState.SETUP_RETRY, 0),
    ],
)
async def test_setup_errors(
    hass, aioclient_mock, entry, code, state, reauth_flows
) -> None:
    mock_api(aioclient_mock, **error_response(401, code))
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    assert entry.state is state
    flows = hass.config_entries.flow.async_progress()
    assert len(flows) == reauth_flows
    assert all(flow["context"]["source"] == SOURCE_REAUTH for flow in flows)


async def test_diagnostics_hold_no_private_data(hass, aioclient_mock, entry) -> None:
    values = BASE_VALUES | {"gps": {"value": "51.5"}}
    mock_api(aioclient_mock, json=make_payload(values))
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    # A failed refresh must not leak the channel through the error message.
    mock_api(aioclient_mock, **error_response(400, "request_too_fast"))
    await entry.runtime_data.async_refresh()

    result = await async_get_config_entry_diagnostics(hass, entry)
    assert result["last_error_type"] == "UpdateFailed"
    assert result["last_values"] == BASE_VALUES
    assert result["field_labels"] == {"field1": "Temperature"}
    assert set(result["channel"]) == {"product_id", "net", "last_entry_date"}

    dump = json.dumps(result)
    for private in (
        API_KEY,
        CHANNEL,
        SERIAL,
        "Jane",
        "AA:BB",
        "203.0.113.7",
        "51.5",
        "-0.12",
    ):
        assert private not in dump
