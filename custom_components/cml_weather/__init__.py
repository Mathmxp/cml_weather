"""Centro Meteo Lombardo integration."""

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady

from .coordinator import CmlCoordinator, get_coordinator

type CmlConfigEntry = ConfigEntry[CmlCoordinator]
PLATFORMS = [Platform.SENSOR, Platform.WEATHER]


async def async_setup_entry(hass: HomeAssistant, entry: CmlConfigEntry) -> bool:
    """Load a station using the shared network snapshot."""
    coordinator = get_coordinator(hass)
    coordinator.update_interval_from_entries()
    await coordinator.async_ensure_snapshot()
    if not coordinator.last_update_success:
        raise ConfigEntryNotReady("CML snapshot unavailable")
    entry.runtime_data = coordinator
    entry.async_on_unload(entry.add_update_listener(_async_update_options))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def _async_update_options(hass: HomeAssistant, entry: CmlConfigEntry) -> None:
    """Apply polling options."""
    entry.runtime_data.update_interval_from_entries()
    await entry.runtime_data.async_request_refresh()


async def async_unload_entry(hass: HomeAssistant, entry: CmlConfigEntry) -> bool:
    """Unload the station platforms."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(hass: HomeAssistant, entry: CmlConfigEntry) -> None:
    """Recalculate the interval after a station has been removed."""
    get_coordinator(hass).update_interval_from_entries()
