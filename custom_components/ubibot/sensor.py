"""Ubibot sensor."""

from __future__ import annotations

import logging
import math
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    LIGHT_LUX,
    PERCENTAGE,
    SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
    EntityCategory,
    UnitOfElectricPotential,
    UnitOfTemperature,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from .const import CONF_CHANNEL, DOMAIN, MODELS
from .coordinator import UbibotConfigEntry, UbibotCoordinator

_LOGGER = logging.getLogger(__name__)

# The coordinator does the polling, so entities never update on their own.
PARALLEL_UPDATES = 0

# Value of the channel's `net` field when Ubibot considers the device offline.
_NET_OFFLINE = "0"


def _field_value(channel: dict[str, Any], field: str) -> float | None:
    """Return the latest value of a field; Ubibot sends numbers as strings."""
    field_data = channel["last_values"].get(field)
    if not isinstance(field_data, dict):
        return None

    value = field_data.get("value")
    if value is None or isinstance(value, bool):
        return None

    try:
        numeric = float(value)
    except (TypeError, ValueError):
        _LOGGER.debug("Invalid numeric value for %s: %r", field, value)
        return None
    return numeric if math.isfinite(numeric) else None


def _field_int(channel: dict[str, Any], field: str) -> int | None:
    """Return the latest value of a field as an integer."""
    value = _field_value(channel, field)
    return None if value is None else int(value)


def _last_sync(channel: dict[str, Any]) -> datetime | None:
    """Return when the device last sent data to the Ubibot cloud."""
    raw = channel.get("last_entry_date")
    if not isinstance(raw, str) or (parsed := dt_util.parse_datetime(raw)) is None:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC)


@dataclass(frozen=True, kw_only=True)
class UbibotSensorEntityDescription(SensorEntityDescription):
    """Describe a Ubibot sensor."""

    value_fn: Callable[[dict[str, Any]], float | int | datetime | None]
    # Set for optional hardware: the entity is created once this field appears.
    required_field: str | None = None
    # Keep showing the value while the device is offline.
    available_offline: bool = False


SENSORS: tuple[UbibotSensorEntityDescription, ...] = (
    UbibotSensorEntityDescription(
        key="temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda channel: _field_value(channel, "field1"),
    ),
    UbibotSensorEntityDescription(
        key="humidity",
        device_class=SensorDeviceClass.HUMIDITY,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda channel: _field_value(channel, "field2"),
    ),
    UbibotSensorEntityDescription(
        key="lux",
        device_class=SensorDeviceClass.ILLUMINANCE,
        native_unit_of_measurement=LIGHT_LUX,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda channel: _field_value(channel, "field3"),
    ),
    UbibotSensorEntityDescription(
        key="wifi_rssi",
        translation_key="wifi_rssi",
        device_class=SensorDeviceClass.SIGNAL_STRENGTH,
        native_unit_of_measurement=SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda channel: _field_int(channel, "field5"),
    ),
    # Supply voltage: USB or battery, whichever powers the device.
    UbibotSensorEntityDescription(
        key="voltage",
        device_class=SensorDeviceClass.VOLTAGE,
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        suggested_display_precision=2,
        value_fn=lambda channel: _field_value(channel, "field4"),
        required_field="field4",
    ),
    UbibotSensorEntityDescription(
        key="temperature_ext",
        translation_key="temperature_ext",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda channel: _field_value(channel, "field9"),
        required_field="field9",
    ),
    UbibotSensorEntityDescription(
        key="humidity_ext",
        translation_key="humidity_ext",
        device_class=SensorDeviceClass.HUMIDITY,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda channel: _field_value(channel, "field10"),
        required_field="field10",
    ),
    UbibotSensorEntityDescription(
        key="last_sync",
        translation_key="last_sync",
        device_class=SensorDeviceClass.TIMESTAMP,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=_last_sync,
        available_offline=True,
    ),
)


class UbibotSensor(CoordinatorEntity[UbibotCoordinator], SensorEntity):
    """Representation of a Ubibot Sensor."""

    _attr_has_entity_name = True
    entity_description: UbibotSensorEntityDescription

    def __init__(
        self,
        coordinator: UbibotCoordinator,
        description: UbibotSensorEntityDescription,
        channel_id: str,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        self.entity_description = description
        # Never change this format: it ties entities to their IDs and history.
        self._attr_unique_id = f"{channel_id}_{description.key}"

        channel = coordinator.channel_data
        product_id = channel.get("product_id")
        if serial := channel.get("full_serial"):
            self._attr_device_info = DeviceInfo(
                identifiers={(DOMAIN, serial)},
                name=serial,
                manufacturer="Ubibot",
                model=MODELS.get(product_id, product_id),
            )

    @property
    def available(self) -> bool:
        """Return if the value is current.

        The cloud keeps serving the last readings of an offline device.
        """
        if not super().available:
            return False
        return (
            self.entity_description.available_offline
            or str(self.coordinator.channel_data.get("net")) != _NET_OFFLINE
        )

    @property
    def native_value(self) -> float | int | datetime | None:
        """Return the native value of the sensor."""
        return self.entity_description.value_fn(self.coordinator.channel_data)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: UbibotConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Ubibot sensors from a config entry."""
    coordinator = entry.runtime_data
    pending = list(SENSORS)

    @callback
    def _add_available_sensors() -> None:
        """Add sensors whose data is present, including probes attached later."""
        last_values = coordinator.channel_data["last_values"]
        ready = [
            description
            for description in pending
            if description.required_field is None
            or description.required_field in last_values
        ]
        if not ready:
            return
        for description in ready:
            pending.remove(description)
        async_add_entities(
            UbibotSensor(coordinator, description, entry.data[CONF_CHANNEL])
            for description in ready
        )

    _add_available_sensors()
    entry.async_on_unload(coordinator.async_add_listener(_add_available_sensors))
