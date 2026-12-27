"""Shared fixtures using Home Assistant Core."""

import shutil
from pathlib import Path

import pytest
import pytest_asyncio
from homeassistant import config_entries
from homeassistant.core import HomeAssistant

from custom_components.cml_weather.api import parse_feed
from custom_components.cml_weather.const import CONF_STATION, DOMAIN
from custom_components.cml_weather.coordinator import get_coordinator


@pytest.fixture
def feed():
    return (Path(__file__).parent / "fixtures" / "snapshot.js").read_text()


@pytest.fixture
def snapshot(feed):
    return parse_feed(feed)


@pytest_asyncio.fixture
async def hass(tmp_path, monkeypatch):
    monkeypatch.setattr(
        "custom_components.cml_weather.coordinator.async_get_clientsession", lambda hass: None
    )
    shutil.copytree(Path(__file__).parents[1] / "custom_components", tmp_path / "custom_components")
    instance = HomeAssistant(str(tmp_path))
    instance.config_entries = config_entries.ConfigEntries(instance, {})
    try:
        yield instance
    finally:
        await instance.async_stop(force=True)


@pytest.fixture
def entry_factory(hass):
    def make_entry(station_id="98765", options=None):
        entry = config_entries.ConfigEntry(
            version=1,
            minor_version=1,
            domain=DOMAIN,
            title="Example Station",
            data={CONF_STATION: station_id},
            source="user",
            options=options or {},
            unique_id=station_id,
            discovery_keys={},
            subentries_data=[],
        )
        entry.runtime_data = get_coordinator(hass)
        return entry

    return make_entry
