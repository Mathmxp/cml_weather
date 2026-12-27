"""Individual CML station measurements."""

from homeassistant.components.sensor import SensorDeviceClass as DeviceClass
from homeassistant.components.sensor import (
    SensorEntity,
    SensorEntityDescription,
)
from homeassistant.components.sensor import SensorStateClass as StateClass
from homeassistant.const import (
    DEGREE,
    PERCENTAGE,
    UnitOfLength,
    UnitOfPrecipitationDepth,
    UnitOfPressure,
    UnitOfSpeed,
    UnitOfTemperature,
    UnitOfVolumetricFlux,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import CmlConfigEntry
from .const import CONF_STATION
from .entity import CmlEntity

DESCRIPTIONS = (
    SensorEntityDescription(
        key="temperature",
        translation_key="temperature",
        device_class=DeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=StateClass.MEASUREMENT,
    ),
    SensorEntityDescription(
        key="temperature_max",
        translation_key="temperature_max",
        device_class=DeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
    ),
    SensorEntityDescription(
        key="temperature_min",
        translation_key="temperature_min",
        device_class=DeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
    ),
    SensorEntityDescription(
        key="humidity",
        translation_key="humidity",
        device_class=DeviceClass.HUMIDITY,
        native_unit_of_measurement=PERCENTAGE,
        state_class=StateClass.MEASUREMENT,
    ),
    SensorEntityDescription(
        key="dew_point",
        translation_key="dew_point",
        device_class=DeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=StateClass.MEASUREMENT,
    ),
    SensorEntityDescription(
        key="pressure",
        translation_key="pressure",
        device_class=DeviceClass.ATMOSPHERIC_PRESSURE,
        native_unit_of_measurement=UnitOfPressure.HPA,
        state_class=StateClass.MEASUREMENT,
    ),
    SensorEntityDescription(
        key="wind_speed",
        translation_key="wind_speed",
        device_class=DeviceClass.WIND_SPEED,
        native_unit_of_measurement=UnitOfSpeed.KILOMETERS_PER_HOUR,
        state_class=StateClass.MEASUREMENT,
    ),
    SensorEntityDescription(
        key="wind_gust_max",
        translation_key="wind_gust_max",
        device_class=DeviceClass.WIND_SPEED,
        native_unit_of_measurement=UnitOfSpeed.KILOMETERS_PER_HOUR,
    ),
    SensorEntityDescription(
        key="wind_bearing",
        translation_key="wind_bearing",
        native_unit_of_measurement=DEGREE,
    ),
    *(
        SensorEntityDescription(
            key=key,
            translation_key=key,
            device_class=DeviceClass.PRECIPITATION,
            native_unit_of_measurement=UnitOfPrecipitationDepth.MILLIMETERS,
            state_class=StateClass.TOTAL_INCREASING,
        )
        for key in ("rain_today", "rain_month", "rain_year")
    ),
    SensorEntityDescription(
        key="rain_rate",
        translation_key="rain_rate",
        device_class=DeviceClass.PRECIPITATION_INTENSITY,
        native_unit_of_measurement=UnitOfVolumetricFlux.MILLIMETERS_PER_HOUR,
        state_class=StateClass.MEASUREMENT,
    ),
    SensorEntityDescription(
        key="observation",
        translation_key="observation",
        device_class=DeviceClass.TIMESTAMP,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    SensorEntityDescription(
        key="altitude",
        translation_key="altitude",
        device_class=DeviceClass.DISTANCE,
        native_unit_of_measurement=UnitOfLength.METERS,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant, entry: CmlConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Discover sensors as a station provides measurements."""
    coordinator = entry.runtime_data
    station_id = entry.data[CONF_STATION]
    added: set[str] = set()

    @callback
    def discover() -> None:
        station = (coordinator.data or {}).get(station_id)
        if station is None:
            return
        supported = set(station.values)
        if station.observed_at is not None:
            supported.add("observation")
        if station.altitude is not None:
            supported.add("altitude")
        entities = [
            CmlSensor(entry, description)
            for description in DESCRIPTIONS
            if description.key in supported - added
        ]
        if entities:
            added.update(entity.entity_description.key for entity in entities)
            async_add_entities(entities)

    entry.async_on_unload(coordinator.async_add_listener(discover))
    discover()


class CmlSensor(CmlEntity, SensorEntity):
    """Expose one reported field."""

    def __init__(self, entry: CmlConfigEntry, description: SensorEntityDescription) -> None:
        super().__init__(entry)
        self.entity_description = description
        self._attr_unique_id = f"{self.station_id}_{description.key}"

    @property
    def available(self) -> bool:
        if self.entity_description.key in {"altitude", "observation"}:
            return self.coordinator.last_update_success and self.native_value is not None
        return super().available and self.native_value is not None

    @property
    def native_value(self):
        if (station := self.station) is None:
            return None
        match self.entity_description.key:
            case "altitude":
                return station.altitude
            case "observation":
                return station.observed_at
            case key:
                return station.values.get(key)
