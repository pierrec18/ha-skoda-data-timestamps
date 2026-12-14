"""True vehicle-capture times, not HA state-change or polling times."""

from datetime import datetime
from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from . import TimestampConfigEntry
from .const import DOMAIN

# A single last vehicle capture: the newest valid resource timestamp.
# This does not imply that every resource was captured at that time.
RESOURCES = ("charging", "odometer", "status", "air_conditioning")


def captured_at(vehicle: Any, resource: str) -> datetime | None:
    """Parse an API capture time; absent, malformed or naive times stay unknown."""
    section = getattr(vehicle, resource, None)
    raw = getattr(section, "car_captured_timestamp", None)
    if not isinstance(raw, str):
        return None
    try:
        value = dt_util.parse_datetime(raw)
    except ValueError, TypeError, OverflowError:
        return None
    if value is None or value.tzinfo is None or value.utcoffset() is None:
        return None
    return dt_util.as_utc(value)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: TimestampConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Expose exactly one last-capture sensor per vehicle."""
    async_add_entities([CaptureTimestampSensor(entry)])


class CaptureTimestampSensor(CoordinatorEntity, SensorEntity):
    """Listen to the official coordinator without initiating refreshes."""

    _attr_has_entity_name = True
    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_icon = "mdi:clock-check-outline"

    def __init__(self, entry: TimestampConfigEntry) -> None:
        self._entry = entry
        runtime = entry.runtime_data
        super().__init__(runtime.coordinator)
        self._attr_unique_id = f"{runtime.source.entry_id}_last_captured_at"
        self._attr_translation_key = "last_captured_at"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, runtime.source.entry_id)},
            name=f"{runtime.source.title} · Data timestamps",
            manufacturer="Škoda timestamp companion",
            model="Read-only official integration companion",
        )

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.async_on_remove(
            self._entry.runtime_data.source.async_on_state_change(
                self.async_write_ha_state
            )
        )

    @property
    def available(self) -> bool:
        """Never present stale cache as live when the source has stopped."""
        return (
            self._entry.runtime_data.source.state is ConfigEntryState.LOADED
            and super().available
        )

    @property
    def native_value(self) -> datetime | None:
        vehicle = self.coordinator.data.vehicle_response.vehicle
        timestamps = [
            timestamp
            for resource in RESOURCES
            if (timestamp := captured_at(vehicle, resource)) is not None
        ]
        return max(timestamps, default=None)

    async def async_update(self) -> None:
        """Refresh only the local state; polling is exclusively owned by Škoda."""
        self.async_write_ha_state()
