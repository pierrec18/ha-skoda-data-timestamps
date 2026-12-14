"""Secret-free diagnostics drawn only from the official in-memory cache."""

from homeassistant.core import HomeAssistant

from . import TimestampConfigEntry
from .sensor import RESOURCES


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: TimestampConfigEntry
) -> dict:
    """Never include config-entry data, API client, VIN, coordinates or credentials."""
    runtime = entry.runtime_data
    vehicle = runtime.coordinator.data.vehicle_response.vehicle
    return {
        "source_state": runtime.source.state.value,
        "source_last_update_success": runtime.coordinator.last_update_success,
        "raw_car_captured_timestamps": {
            resource: getattr(
                getattr(vehicle, resource, None), "car_captured_timestamp", None
            )
            for resource in RESOURCES
        },
    }
