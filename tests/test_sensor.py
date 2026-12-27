"""Test observation availability and field presence."""

from datetime import timedelta

import pytest

from custom_components.cml_weather import entity
from custom_components.cml_weather.sensor import DESCRIPTIONS, CmlSensor, async_setup_entry


@pytest.mark.asyncio
async def test_discovery_only_adds_reported_fields(hass, snapshot, entry_factory):
    entry = entry_factory()
    entry.runtime_data.data = snapshot
    entity_keys = []

    def add_entities(entities):
        entity_keys.extend(item.entity_description.key for item in entities)

    await async_setup_entry(hass, entry, add_entities)
    assert set(entity_keys) == set(snapshot["98765"].values) | {"altitude", "observation"}
    entry.runtime_data.async_update_listeners()
    assert len(entity_keys) == len(set(entity_keys))


@pytest.mark.asyncio
async def test_temperature_and_stale_observation(snapshot, entry_factory, monkeypatch):
    entry = entry_factory()
    entry.runtime_data.data = snapshot
    observation = snapshot["98765"].observed_at
    description = next(item for item in DESCRIPTIONS if item.key == "temperature")
    sensor = CmlSensor(entry, description)
    monkeypatch.setattr(entity.dt_util, "utcnow", lambda: observation + timedelta(minutes=1))
    assert sensor.available
    assert sensor.native_value == -1.2
    monkeypatch.setattr(entity.dt_util, "utcnow", lambda: observation + timedelta(minutes=16))
    assert not sensor.available
