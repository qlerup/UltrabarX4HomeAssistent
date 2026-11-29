"""Select the Home Assistant entities visible to UltraBar."""

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import DOMAIN, DOMAINS, INCLUDE, EXCLUDE


def selection_schema(hass, saved):
    active_domains = {entity.split(".", 1)[0] for entity in hass.states.async_entity_ids()}
    domains = sorted(active_domains.union(saved.get(DOMAINS, [])))
    entities = selector.EntitySelector(selector.EntitySelectorConfig(multiple=True))
    return vol.Schema({
        vol.Optional(key, description={"suggested_value": saved.get(key, [])}): field
        for key, field in (
            (DOMAINS, selector.SelectSelector(selector.SelectSelectorConfig(
                options=domains, multiple=True, mode=selector.SelectSelectorMode.DROPDOWN
            ))),
            (INCLUDE, entities),
            (EXCLUDE, entities),
        )
    })


class UltraBarConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        if self._async_current_entries():
            return self.async_abort(reason="single_instance_allowed")
        if user_input is not None:
            return self.async_create_entry(title="UltraBar", data={}, options=user_input)
        return self.async_show_form(step_id="user", data_schema=selection_schema(self.hass, {}))

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return UltraBarOptionsFlow()


class UltraBarOptionsFlow(config_entries.OptionsFlow):
    async def async_step_init(self, user_input=None):
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)
        return self.async_show_form(
            step_id="init", data_schema=selection_schema(self.hass, self.config_entry.options)
        )
