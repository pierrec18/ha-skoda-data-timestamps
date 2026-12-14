"""Choose an existing official Škoda entry; credentials are never requested."""

from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.core import HomeAssistant

from .const import CONF_SOURCE_ENTRY, DOMAIN, SOURCE_DOMAIN


def sources(hass: HomeAssistant) -> dict[str, str]:
    """List official sources, without inspecting their authentication data."""
    return {
        entry.entry_id: entry.title
        for entry in hass.config_entries.async_entries(SOURCE_DOMAIN)
    }


class SkodaTimestampConfigFlow(ConfigFlow, domain=DOMAIN):
    """One read-only companion per official config entry."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Link an official integration."""
        entries = sources(self.hass)
        if not entries:
            return self.async_abort(reason="no_source")
        errors = {}
        if user_input is not None:
            selected = user_input.get(CONF_SOURCE_ENTRY)
            if selected not in entries:
                errors["base"] = "invalid_source"
            else:
                await self.async_set_unique_id(selected)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=f"{entries[selected]} · Data timestamps",
                    data={CONF_SOURCE_ENTRY: selected},
                )
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({vol.Required(CONF_SOURCE_ENTRY): vol.In(entries)}),
            errors=errors,
        )
