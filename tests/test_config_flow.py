"""Tests for the Ubibot config flow."""

from __future__ import annotations

from unittest.mock import patch

import pytest
from homeassistant.config_entries import SOURCE_USER
from homeassistant.data_entry_flow import FlowResultType

from custom_components.ubibot.const import DOMAIN

from .conftest import API_KEY, CHANNEL, error_response, make_payload, mock_api

USER_INPUT = {"api_key": f" {API_KEY} ", "channel": f" {CHANNEL} "}
ERRORS = [
    (error_response(401, "permission_denied_force_log_off"), "invalid_auth"),
    (error_response(400, "invalid_channel_id"), "invalid_channel"),
    (error_response(400, "request_too_fast"), "cannot_connect"),
    ({"exc": TimeoutError()}, "cannot_connect"),
    ({"exc": RuntimeError()}, "unknown"),
]


async def test_user_flow(hass, aioclient_mock) -> None:
    mock_api(aioclient_mock, json=make_payload())
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {}

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], USER_INPUT
    )
    await hass.async_block_till_done()

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == f"Ubibot Channel {CHANNEL}"
    assert result["result"].unique_id == CHANNEL
    assert result["data"] == {
        "api_key": API_KEY,
        "channel": CHANNEL,
        "scan_interval": 300,
    }


@pytest.mark.parametrize(("response", "error"), ERRORS)
async def test_user_flow_recovers_from_errors(
    hass, aioclient_mock, response, error
) -> None:
    mock_api(aioclient_mock, **response)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}, data=USER_INPUT
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": error}

    mock_api(aioclient_mock, json=make_payload())
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], USER_INPUT
    )
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_duplicate_channel_aborts(hass, aioclient_mock, entry) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}, data=USER_INPUT
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"
    assert aioclient_mock.call_count == 0


@pytest.mark.parametrize(("response", "error"), ERRORS)
async def test_reauth(hass, aioclient_mock, entry, response, error) -> None:
    result = await entry.start_reauth_flow(hass)
    assert result["step_id"] == "reauth_confirm"

    mock_api(aioclient_mock, **response)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"api_key": "wrong"}
    )
    assert result["errors"] == {"base": error}
    assert entry.data["api_key"] == API_KEY

    mock_api(aioclient_mock, json=make_payload())
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"api_key": " new-key "}
    )
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reauth_successful"
    assert entry.data == {
        "api_key": "new-key",
        "channel": CHANNEL,
        "scan_interval": 300,
    }


@pytest.mark.parametrize(
    ("user_input", "expected_key"),
    [
        ({"scan_interval": 600}, API_KEY),
        ({"api_key": " ", "scan_interval": 600}, API_KEY),
        ({"api_key": "new-key", "scan_interval": 600}, "new-key"),
    ],
)
async def test_reconfigure(
    hass, aioclient_mock, entry, user_input, expected_key
) -> None:
    result = await entry.start_reconfigure_flow(hass)
    assert result["step_id"] == "reconfigure"

    mock_api(aioclient_mock, **error_response(400, "request_too_fast"))
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], user_input
    )
    assert result["errors"] == {"base": "cannot_connect"}
    assert entry.data["scan_interval"] == 300

    mock_api(aioclient_mock, json=make_payload())
    with patch.object(hass.config_entries, "async_schedule_reload") as reload_entry:
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], user_input
        )
    assert result["reason"] == "reconfigure_successful"
    assert entry.data["api_key"] == expected_key
    assert entry.data["scan_interval"] == 600
    reload_entry.assert_called_once_with(entry.entry_id)
