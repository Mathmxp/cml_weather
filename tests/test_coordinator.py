"""Test shared fetching and recovery."""

import asyncio
from unittest.mock import AsyncMock

import pytest

from custom_components.cml_weather import coordinator
from custom_components.cml_weather.api import FeedError


@pytest.mark.asyncio
async def test_concurrent_discovery_shares_request(hass, snapshot, monkeypatch):
    fetch = AsyncMock(return_value=snapshot)
    monkeypatch.setattr(coordinator, "async_fetch", fetch)
    shared = coordinator.get_coordinator(hass)
    assert shared is coordinator.get_coordinator(hass)
    await asyncio.gather(shared.async_ensure_snapshot(), shared.async_ensure_snapshot())
    fetch.assert_awaited_once()
    assert len(shared.data) == 2


@pytest.mark.asyncio
async def test_recovers_after_bad_feed(hass, snapshot, monkeypatch):
    fetch = AsyncMock(side_effect=[FeedError("invalid test response"), snapshot])
    monkeypatch.setattr(coordinator, "async_fetch", fetch)
    shared = coordinator.get_coordinator(hass)
    await shared.async_refresh()
    assert not shared.last_update_success
    await shared.async_refresh()
    assert shared.last_update_success
    assert shared.data == snapshot
