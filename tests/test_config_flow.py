"""Test discovery and station options through config flows."""

from dataclasses import replace
from datetime import UTC, datetime
from unittest.mock import AsyncMock

import pytest
from homeassistant.data_entry_flow import FlowResultType

from custom_components.cml_weather import coordinator
from custom_components.cml_weather.config_flow import CmlConfigFlow
from custom_components.cml_weather.const import CONF_STATION


@pytest.mark.asyncio
async def test_station_selection(hass, snapshot, monkeypatch):
    monkeypatch.setattr(coordinator, "async_fetch", AsyncMock(return_value=snapshot))
    flow = CmlConfigFlow()
    flow.hass = hass
    flow.context = {"source": "user"}
    result = await flow.async_step_user()
    assert result["type"] is FlowResultType.FORM
    result = await flow.async_step_user({CONF_STATION: "98765"})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Example Station"


@pytest.mark.asyncio
async def test_entry_lifecycle(hass, snapshot, monkeypatch):
    """Set up two stations through Home Assistant and unload them independently."""
    from homeassistant import loader
    from homeassistant.helpers import device_registry, entity_registry, frame, restore_state
    from homeassistant.helpers.storage import get_internal_store_manager

    snapshot["98765"] = replace(snapshot["98765"], observed_at=datetime.now(UTC))
    fetch = AsyncMock(return_value=snapshot)
    monkeypatch.setattr(coordinator, "async_fetch", fetch)
    frame.async_setup(hass)
    loader.async_setup(hass)
    device_registry.async_setup(hass)
    await get_internal_store_manager(hass).async_initialize()
    await hass.config_entries.async_initialize()
    await device_registry.async_load(hass, load_empty=True)
    await entity_registry.async_load(hass, load_empty=True)
    await restore_state.async_load(hass, load_empty=True)
    result = await hass.config_entries.flow.async_init("cml_weather", context={"source": "user"})
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_STATION: "98765"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    first = result["result"]
    result = await hass.config_entries.flow.async_init("cml_weather", context={"source": "user"})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_STATION: "slug:offline"}
    )
    second = result["result"]
    await hass.async_block_till_done()
    fetch.assert_awaited_once()
    assert len(hass.states.async_entity_ids("weather")) == 2
    assert hass.states.get("weather.example_station").state == "unknown"
    assert hass.states.get("weather.example_station").attributes["temperature"] == -1.2
    assert await hass.config_entries.async_reload(first.entry_id)
    await hass.config_entries.async_remove(second.entry_id)
    await hass.async_block_till_done()
    assert len(hass.states.async_entity_ids("weather")) == 1
