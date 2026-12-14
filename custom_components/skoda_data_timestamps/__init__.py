"""Expose vehicle capture timestamps from the official Škoda coordinator."""

from dataclasses import dataclass
from typing import Any

from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryNotReady

from .const import CONF_SOURCE_ENTRY, SOURCE_DOMAIN

PLATFORMS = [Platform.SENSOR]


@dataclass
class RuntimeData:
    """The selected official entry and its existing coordinator."""

    source: ConfigEntry
    coordinator: Any


type TimestampConfigEntry = ConfigEntry[RuntimeData]


async def async_setup_entry(hass: HomeAssistant, entry: TimestampConfigEntry) -> None:
    """Attach to an already authenticated official entry, without API calls."""
    source = hass.config_entries.async_get_entry(entry.data[CONF_SOURCE_ENTRY])
    if source is None or source.domain != SOURCE_DOMAIN:
        raise ConfigEntryNotReady("The selected official Škoda entry is missing")
    if source.state is not ConfigEntryState.LOADED:
        raise ConfigEntryNotReady("Waiting for the official Škoda integration")
    coordinator = getattr(getattr(source, "runtime_data", None), "coordinator", None)
    if coordinator is None or not hasattr(coordinator, "async_add_listener"):
        raise ConfigEntryNotReady("Official Škoda coordinator is not available")
    entry.runtime_data = RuntimeData(source, coordinator)

    @callback
    def source_state_changed() -> None:
        # A reloaded source owns a NEW coordinator. Reattach after it has loaded.
        if source.state is ConfigEntryState.LOADED:
            hass.async_create_task(
                hass.config_entries.async_reload(entry.entry_id),
                f"Reload Škoda timestamp companion {entry.entry_id}",
            )

    entry.async_on_unload(source.async_on_state_change(source_state_changed))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)


async def async_unload_entry(hass: HomeAssistant, entry: TimestampConfigEntry) -> None:
    """Remove only companion sensors; never touch the official entry."""
    await hass.config_entries.async_unload_platforms_or_raise(entry, PLATFORMS)
