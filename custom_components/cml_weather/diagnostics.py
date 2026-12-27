"""Integration diagnostics without observation values."""

from homeassistant.core import HomeAssistant

from . import CmlConfigEntry
from .const import CONF_STATION


async def async_get_config_entry_diagnostics(hass: HomeAssistant, entry: CmlConfigEntry) -> dict:
    """Summarize snapshot status and field presence."""
    coordinator = entry.runtime_data
    snapshot = coordinator.data or {}
    station = snapshot.get(entry.data[CONF_STATION])
    return {
        "last_update_success": coordinator.last_update_success,
        "station_count": len(snapshot),
        "station_present": station is not None,
        "observation_timestamp_present": bool(station and station.observed_at),
        "reported_fields": sorted(station.values) if station else [],
        "effective_poll_minutes": coordinator.update_interval.total_seconds() / 60,
    }
