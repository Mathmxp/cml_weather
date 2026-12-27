"""Shared station device identity and observation availability."""

from datetime import timedelta

from homeassistant.core import callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.event import async_track_point_in_utc_time
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from .api import Station
from .const import ATTRIBUTION, CONF_STATION, DOMAIN
from .coordinator import CmlCoordinator

MAX_OBSERVATION_AGE = timedelta(minutes=15)


class CmlEntity(CoordinatorEntity[CmlCoordinator]):
    """Base entity bound to a single station."""

    _attr_has_entity_name = True
    _attr_attribution = ATTRIBUTION

    def __init__(self, entry) -> None:
        super().__init__(entry.runtime_data, context=entry.data[CONF_STATION])
        self._cancel_expiry = None
        self.station_id = entry.data[CONF_STATION]
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, self.station_id)},
            manufacturer="Centro Meteo Lombardo",
            name=entry.title,
        )

    @property
    def station(self) -> Station | None:
        """Return the station in the current snapshot."""
        return (self.coordinator.data or {}).get(self.station_id)

    @property
    def available(self) -> bool:
        """Indicate that the station has a recent observation."""
        station = self.station
        return (
            super().available
            and station is not None
            and station.observed_at is not None
            and bool(station.values)
            and timedelta(0) <= dt_util.utcnow() - station.observed_at < MAX_OBSERVATION_AGE
        )

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.async_on_remove(self._clear_expiry)
        self._schedule_expiry()

    @callback
    def _handle_coordinator_update(self) -> None:
        self._schedule_expiry()
        super()._handle_coordinator_update()

    @callback
    def _clear_expiry(self) -> None:
        if self._cancel_expiry is not None:
            self._cancel_expiry()
            self._cancel_expiry = None

    @callback
    def _schedule_expiry(self) -> None:
        self._clear_expiry()
        if (station := self.station) is None or station.observed_at is None:
            return
        expiry = station.observed_at + MAX_OBSERVATION_AGE
        if expiry > dt_util.utcnow():
            self._cancel_expiry = async_track_point_in_utc_time(self.hass, self._expire, expiry)

    @callback
    def _expire(self, now) -> None:
        self._cancel_expiry = None
        self.async_write_ha_state()
