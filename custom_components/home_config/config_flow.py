"""Setup dialog: asks for the household-specific values the bundle needs."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import selector

from .const import (
    CONF_EXTERNAL_URL,
    CONF_WINDOW_DELAY,
    DOMAIN,
    ENTITY_SETTINGS,
    NOTIFY_SETTINGS,
    SETTING_DEFAULTS,
    TEXT_SETTINGS,
    WINDOW_SETTINGS,
)


def _notify_options(hass: HomeAssistant) -> list[str]:
    services = hass.services.async_services_for_domain("notify")
    return sorted(f"notify.{name}" for name in services if name not in ("send_message",))


def _schema(hass: HomeAssistant, current: dict[str, Any]) -> vol.Schema:
    notify = selector.SelectSelector(
        selector.SelectSelectorConfig(
            options=_notify_options(hass),
            custom_value=True,
            mode=selector.SelectSelectorMode.DROPDOWN,
        )
    )
    fields: dict[Any, Any] = {}
    order = [
        "person_1", "person_1_notify", "person_1_tracker",
        "person_2", "person_2_notify", "person_2_tracker",
        "announce_notify", "announce_all_notify", "wled_host",
    ]
    for key in order:
        default = current.get(key)
        marker = vol.Required(key, default=default) if default else vol.Required(key)
        if key in ENTITY_SETTINGS:
            fields[marker] = selector.EntitySelector(
                selector.EntitySelectorConfig(domain=ENTITY_SETTINGS[key])
            )
        elif key in NOTIFY_SETTINGS:
            fields[marker] = notify
        elif key in TEXT_SETTINGS:
            fields[marker] = selector.TextSelector()
    for key in WINDOW_SETTINGS:
        fields[vol.Optional(key, default=current.get(key, SETTING_DEFAULTS[key]))] = selector.EntitySelector(
            selector.EntitySelectorConfig(domain="binary_sensor", multiple=True)
        )
    fields[
        vol.Optional(CONF_WINDOW_DELAY, default=current.get(CONF_WINDOW_DELAY, SETTING_DEFAULTS[CONF_WINDOW_DELAY]))
    ] = selector.NumberSelector(
        selector.NumberSelectorConfig(min=0, max=30, step=1, unit_of_measurement="min", mode=selector.NumberSelectorMode.BOX)
    )
    fields[
        vol.Optional(CONF_EXTERNAL_URL, description={"suggested_value": current.get(CONF_EXTERNAL_URL, "")})
    ] = selector.TextSelector(selector.TextSelectorConfig(type=selector.TextSelectorType.URL))
    return vol.Schema(fields)


class HomeConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(title="Home config", data=user_input)
        return self.async_show_form(step_id="user", data_schema=_schema(self.hass, {}))

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return HomeConfigOptionsFlow()


class HomeConfigOptionsFlow(OptionsFlow):
    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(data=user_input)
        current = {**self.config_entry.data, **self.config_entry.options}
        return self.async_show_form(step_id="init", data_schema=_schema(self.hass, current))
