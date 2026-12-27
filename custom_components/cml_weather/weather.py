"""Observation-only weather entity."""

from homeassistant.components.weather import WeatherEntity
from homeassistant.const import UnitOfPressure, UnitOfSpeed, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import CmlConfigEntry
from .entity import CmlEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: CmlConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Add the configured station."""
    async_add_entities([CmlWeather(entry)])


class CmlWeather(CmlEntity, WeatherEntity):
    """Report only the weather attributes measured by the station."""

    _attr_name = None
    _attr_condition = None
    _attr_native_temperature_unit = UnitOfTemperature.CELSIUS
    _attr_native_pressure_unit = UnitOfPressure.HPA
    _attr_native_wind_speed_unit = UnitOfSpeed.KILOMETERS_PER_HOUR

    def __init__(self, entry: CmlConfigEntry) -> None:
        super().__init__(entry)
        self._attr_unique_id = self.station_id

    def _measurement(self, key: str) -> float | None:
        return station.values.get(key) if (station := self.station) else None

    @property
    def native_temperature(self) -> float | None:
        return self._measurement("temperature")

    @property
    def humidity(self) -> float | None:
        return self._measurement("humidity")

    @property
    def native_dew_point(self) -> float | None:
        return self._measurement("dew_point")

    @property
    def native_pressure(self) -> float | None:
        return self._measurement("pressure")

    @property
    def native_wind_speed(self) -> float | None:
        return self._measurement("wind_speed")

    @property
    def wind_bearing(self) -> float | None:
        return self._measurement("wind_bearing")
