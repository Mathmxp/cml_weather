"""UI station discovery and polling options."""

from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import CONF_INTERVAL, CONF_STATION, DEFAULT_INTERVAL, DOMAIN, MAX_INTERVAL, MIN_INTERVAL
from .coordinator import get_coordinator


class CmlConfigFlow(ConfigFlow, domain=DOMAIN):
    """Configure one station by stable network ID."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Discover stations and let the user choose one."""
        coordinator = get_coordinator(self.hass)
        await coordinator.async_ensure_snapshot()
        if not coordinator.last_update_success or not coordinator.data:
            return self.async_abort(reason="cannot_connect")

        if user_input is not None:
            station_id = user_input[CONF_STATION]
            await self.async_set_unique_id(station_id)
            self._abort_if_unique_id_configured()
            if (station := coordinator.data.get(station_id)) is not None:
                return self.async_create_entry(title=station.name, data=user_input)

        configured = {entry.unique_id for entry in self._async_current_entries()}
        stations = sorted(coordinator.data.values(), key=lambda item: item.name.casefold())
        options = [
            selector.SelectOptionDict(
                value=station.id,
                label=f"{station.name} ({station.province}) · {station.id}",
            )
            for station in stations
            if station.id not in configured
        ]
        if not options:
            return self.async_abort(reason="no_stations")
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_STATION): selector.SelectSelector(
                        selector.SelectSelectorConfig(
                            options=options, mode=selector.SelectSelectorMode.DROPDOWN
                        )
                    )
                }
            ),
            errors={CONF_STATION: "station_missing"} if user_input else {},
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry) -> OptionsFlow:
        """Expose a per-entry polling preference."""
        return CmlOptionsFlow()


class CmlOptionsFlow(OptionsFlow):
    """Configure the polling interval in minutes."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(data=user_input)
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_INTERVAL,
                        default=self.config_entry.options.get(CONF_INTERVAL, DEFAULT_INTERVAL),
                    ): vol.All(vol.Coerce(int), vol.Range(min=MIN_INTERVAL, max=MAX_INTERVAL))
                }
            ),
        )
