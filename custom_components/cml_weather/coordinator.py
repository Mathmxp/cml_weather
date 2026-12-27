"""Share one network snapshot across station entries."""

import asyncio
import logging
from datetime import timedelta
from time import monotonic

from aiohttp import ClientError
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import FeedError, Station, async_fetch
from .const import CONF_INTERVAL, DEFAULT_INTERVAL, DOMAIN

_LOGGER = logging.getLogger(__name__)


class CmlCoordinator(DataUpdateCoordinator[dict[str, Station]]):
    """Poll the network once at the shortest configured interval."""

    def __init__(self, hass: HomeAssistant) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            config_entry=None,
            update_interval=timedelta(minutes=DEFAULT_INTERVAL),
        )
        hass.async_create_task(self.async_register_shutdown())
        self._initial_lock = asyncio.Lock()
        self._last_success: float | None = None

    def update_interval_from_entries(self) -> None:
        """Honor the fastest interval among enabled entries."""
        self.update_interval = timedelta(
            minutes=min(
                (
                    entry.options.get(CONF_INTERVAL, DEFAULT_INTERVAL)
                    for entry in self.hass.config_entries.async_entries(DOMAIN)
                    if entry.disabled_by is None
                ),
                default=DEFAULT_INTERVAL,
            )
        )

    async def async_ensure_snapshot(self) -> None:
        """Coalesce simultaneous setup and discovery requests."""
        async with self._initial_lock:
            if (
                not self.last_update_success
                or self._last_success is None
                or monotonic() - self._last_success >= self.update_interval.total_seconds()
            ):
                await self.async_refresh()

    async def _async_update_data(self) -> dict[str, Station]:
        try:
            snapshot = await async_fetch(async_get_clientsession(self.hass))
        except (ClientError, TimeoutError, FeedError) as err:
            raise UpdateFailed(f"CML snapshot unavailable: {err}") from err
        self._last_success = monotonic()
        return snapshot


def get_coordinator(hass: HomeAssistant) -> CmlCoordinator:
    """Return the shared coordinator, creating it on first use."""
    if DOMAIN not in hass.data:
        hass.data[DOMAIN] = CmlCoordinator(hass)
    return hass.data[DOMAIN]
