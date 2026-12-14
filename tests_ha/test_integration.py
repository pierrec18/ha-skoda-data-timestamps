"""Verify live HA lifecycle with a fake vehicle and zero network access."""

from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.data_entry_flow import InvalidData
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from custom_components.skoda_data_timestamps.const import CONF_SOURCE_ENTRY, DOMAIN
from custom_components.skoda_data_timestamps.sensor import captured_at

from .conftest import MockConfigEntry

STAMP = "2026-12-01T10:00:00+01:00"


def vehicle(stamp=STAMP):
    return SimpleNamespace(
        name="Test vehicle",
        charging=SimpleNamespace(car_captured_timestamp=stamp),
        odometer=SimpleNamespace(car_captured_timestamp="2026-12-01T08:30:00Z"),
        status=None,
        parking_position=None,
        air_conditioning=None,
    )


def data(value=None):
    return SimpleNamespace(vehicle_response=SimpleNamespace(vehicle=value or vehicle()))


async def make_source(hass):
    source = MockConfigEntry(domain="skoda", data={}, unique_id="synthetic-source")
    source.add_to_hass(hass)
    coordinators = []

    async def setup_source(hass, entry):
        coordinator = DataUpdateCoordinator(
            hass,
            __import__("logging").getLogger(__name__),
            name="synthetic",
            config_entry=entry,
        )
        coordinator.async_request_refresh = AsyncMock()
        coordinator.async_set_updated_data(data())
        coordinators.append(coordinator)
        entry.runtime_data = SimpleNamespace(coordinator=coordinator)

    with (
        patch(
            "homeassistant.components.skoda.async_setup_entry", side_effect=setup_source
        ),
        patch(
            "homeassistant.components.skoda.async_unload_entry",
            new=AsyncMock(return_value=None),
        ),
    ):
        assert await hass.config_entries.async_setup(source.entry_id)
    return source, coordinators, setup_source


async def make_companion(hass, source):
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={CONF_SOURCE_ENTRY: source.entry_id},
        unique_id=source.entry_id,
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def sensors(hass):
    return sorted(hass.states.async_all("sensor"), key=lambda state: state.entity_id)


@pytest.mark.parametrize(
    "raw", [None, "", "bad", "2026-12-01T10:00:00", "2026-99-99T10:00:00Z", 123]
)
def test_invalid_capture_times(raw):
    assert captured_at(vehicle(raw), "charging") is None


@pytest.mark.parametrize("raw", ["2026-12-01T10:00:00+01:00", "2026-12-01T09:00:00Z"])
def test_aware_times_are_normalized(raw):
    assert captured_at(vehicle(raw), "charging") == datetime(2026, 12, 1, 9, tzinfo=UTC)


def test_absent_resource():
    assert captured_at(vehicle(), "status") is None


async def test_setup_updates_failure_recovery_unload(hass):
    source, coordinators, _ = await make_source(hass)
    entry = await make_companion(hass, source)
    coordinator = coordinators[-1]
    states = sensors(hass)
    assert len(states) == 1
    assert {s.state for s in states} == {"2026-12-01T09:00:00+00:00"}
    ids = {s.entity_id for s in states}
    coordinator.async_set_updated_data(data(vehicle("2026-12-01T11:00:00Z")))
    await hass.async_block_till_done()
    assert "2026-12-01T11:00:00+00:00" in {s.state for s in sensors(hass)}
    coordinator.async_set_update_error(UpdateFailed("synthetic failure"))
    await hass.async_block_till_done()
    assert all(s.state == "unavailable" for s in sensors(hass))
    coordinator.async_set_updated_data(data(vehicle(None)))
    await hass.async_block_till_done()
    assert {s.state for s in sensors(hass)} == {"2026-12-01T08:30:00+00:00"}
    for state in sensors(hass):
        await hass.data["sensor"].get_entity(state.entity_id).async_update()
    coordinator.async_request_refresh.assert_not_awaited()
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert {s.entity_id for s in sensors(hass)} == ids
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert all(s.state == "unavailable" for s in sensors(hass))
    assert source.state is ConfigEntryState.LOADED
    assert not coordinator._listeners


async def test_source_reload_reattaches_new_coordinator(hass):
    source, coordinators, setup_source = await make_source(hass)
    entry = await make_companion(hass, source)
    original = coordinators[-1]
    with (
        patch(
            "homeassistant.components.skoda.async_setup_entry", side_effect=setup_source
        ),
        patch(
            "homeassistant.components.skoda.async_unload_entry",
            new=AsyncMock(return_value=None),
        ),
    ):
        assert await hass.config_entries.async_unload(source.entry_id)
        await hass.async_block_till_done()
        assert all(s.state == "unavailable" for s in sensors(hass))
        assert await hass.config_entries.async_setup(source.entry_id)
        await hass.async_block_till_done()
    assert len(coordinators) == 2
    assert entry.runtime_data.coordinator is coordinators[-1]
    assert not original._listeners
    coordinators[-1].async_set_updated_data(data(vehicle("2026-12-01T12:00:00Z")))
    await hass.async_block_till_done()
    assert "2026-12-01T12:00:00+00:00" in {s.state for s in sensors(hass)}


async def test_config_flow_source_selection_and_duplicate(hass):
    source, _, _ = await make_source(hass)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": "user"}
    )
    assert result["type"] == "form"
    with pytest.raises(InvalidData):
        await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_SOURCE_ENTRY: "invalid"}
        )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_SOURCE_ENTRY: source.entry_id}
    )
    assert result["type"] == "create_entry"
    await hass.async_block_till_done()
    duplicate = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": "user"}, data={CONF_SOURCE_ENTRY: source.entry_id}
    )
    assert duplicate["type"] == "abort"
    assert duplicate["reason"] == "already_configured"


async def test_no_source_aborts(hass):
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": "user"}
    )
    assert result["type"] == "abort" and result["reason"] == "no_source"


async def test_missing_source_retries(hass):
    entry = MockConfigEntry(
        domain=DOMAIN, data={CONF_SOURCE_ENTRY: "absent"}, unique_id="absent"
    )
    entry.add_to_hass(hass)
    assert not await hass.config_entries.async_setup(entry.entry_id)
    assert entry.state is ConfigEntryState.SETUP_RETRY


async def test_secret_free_diagnostics(hass):
    from custom_components.skoda_data_timestamps.diagnostics import (
        async_get_config_entry_diagnostics,
    )

    source, _, _ = await make_source(hass)
    entry = await make_companion(hass, source)
    result = await async_get_config_entry_diagnostics(hass, entry)
    assert set(result) == {
        "source_state",
        "source_last_update_success",
        "raw_car_captured_timestamps",
    }
    assert result["raw_car_captured_timestamps"]["charging"] == STAMP
    assert result["source_last_update_success"] is True


async def test_single_timestamp_all_unknown_and_resource_order(hass):
    source, coordinators, _ = await make_source(hass)
    await make_companion(hass, source)
    coordinator = coordinators[-1]
    current = vehicle(None)
    current.odometer.car_captured_timestamp = None
    coordinator.async_set_updated_data(data(current))
    await hass.async_block_till_done()
    assert len(sensors(hass)) == 1
    assert sensors(hass)[0].state == "unknown"
    current = vehicle("2026-12-01T08:00:00Z")
    current.status = SimpleNamespace(car_captured_timestamp="2026-12-01T11:00:00+01:00")
    coordinator.async_set_updated_data(data(current))
    await hass.async_block_till_done()
    assert sensors(hass)[0].state == "2026-12-01T10:00:00+00:00"
    assert len(sensors(hass)) == 1
