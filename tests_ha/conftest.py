"""Bootstrap real target Core without the older full fixture plugin."""

from pathlib import Path
from unittest.mock import patch

import aiohttp
import pytest_asyncio
from homeassistant import bootstrap, loader
from homeassistant.config_entries import ConfigEntries, ConfigEntry, ConfigEntryState
from homeassistant.core import HomeAssistant


class MockConfigEntry(ConfigEntry):
    """Use actual Core entries while registering deterministic test entries."""

    def __init__(self, *, domain, data, unique_id, title="Test vehicle"):
        super().__init__(
            domain=domain,
            data=data,
            unique_id=unique_id,
            title=title,
            discovery_keys={},
            minor_version=1,
            options={},
            source="user",
            subentries_data=(),
            version=1,
        )

    def add_to_hass(self, hass):
        hass.config_entries._entries[self.entry_id] = self


@pytest_asyncio.fixture
async def hass(tmp_path):
    (tmp_path / "custom_components").symlink_to(
        Path(__file__).resolve().parents[1] / "custom_components",
        target_is_directory=True,
    )
    instance = HomeAssistant(str(tmp_path))
    instance.config.skip_pip = True
    loader.async_setup(instance)
    instance.config_entries = ConfigEntries(instance, {})
    assert await bootstrap.async_load_base_functionality(instance)
    instance.config.components.add("persistent_notification")
    with patch(
        "homeassistant.helpers.aiohttp_client._async_make_resolver",
        return_value=aiohttp.ThreadedResolver(),
    ):
        yield instance
    for entry in instance.config_entries.async_entries():
        if entry.state is ConfigEntryState.LOADED:
            await instance.config_entries.async_unload(entry.entry_id)
    await instance.async_stop(force=True)
