"""Expose selected Home Assistant entities to UltraBar."""
from aiohttp import web

from homeassistant.auth.permissions.const import POLICY_CONTROL, POLICY_READ
from homeassistant.components.http import HomeAssistantView
from homeassistant.config_entries import ConfigEntryState
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError, Unauthorized
from homeassistant.helpers.http import KEY_HASS

from .const import DOMAIN, DOMAINS, EXCLUDE, INCLUDE

from .controls import capabilities, parameters, service


async def async_setup(hass, config):
    hass.http.register_view(UltraBarCatalog())
    hass.http.register_view(UltraBarEntity())
    return True


async def async_setup_entry(hass, entry):
    return True


async def async_unload_entry(hass, entry):
    return True


def selected_ids(hass):
    entries = hass.config_entries.async_entries(DOMAIN)
    entry = next((e for e in entries if e.state is ConfigEntryState.LOADED), None)
    if entry is None:
        raise web.HTTPNotFound()
    options = entry.options
    selected = set(options.get(INCLUDE, []))
    for domain in options.get(DOMAINS, []):
        selected.update(hass.states.async_entity_ids(domain))
    return selected.difference(options.get(EXCLUDE, []))


def describe(hass, state, permissions):
    actions = []
    if state.state != "unavailable" and permissions.check_entity(state.entity_id, POLICY_CONTROL):
        actions = [action for action in capabilities(state)
                   if hass.services.has_service(state.domain, service(action))]
    return {
        "entity_id": state.entity_id,
        "domain": state.domain,
        "name": state.name,
        "state": state.state,
        "unit_of_measurement": state.attributes.get("unit_of_measurement"),
        "actions": actions,
        "attributes": {key: state.attributes[key] for key in (
            "brightness", "rgb_color", "color_temp_kelvin", "min_color_temp_kelvin",
            "max_color_temp_kelvin", "current_position", "supported_color_modes",
        ) if key in state.attributes},
    }


class UltraBarCatalog(HomeAssistantView):
    url = "/api/ultrabar/v1/entities"
    name = "api:ultrabar:v1:entities"
    requires_auth = True

    async def get(self, request):
        hass = request.app[KEY_HASS]
        permissions = request["hass_user"].permissions
        entities = []
        for entity_id in sorted(selected_ids(hass)):
            if not permissions.check_entity(entity_id, POLICY_READ):
                continue
            if (state := hass.states.get(entity_id)) is not None:
                entities.append(describe(hass, state, permissions))
        return self.json({"entities": entities}, headers={"Cache-Control": "no-store"})


class UltraBarEntity(HomeAssistantView):
    url = "/api/ultrabar/v1/entities/{entity_id}"
    name = "api:ultrabar:v1:entity"
    requires_auth = True

    def selected_state(self, request, entity_id):
        hass = request.app[KEY_HASS]
        permissions = request["hass_user"].permissions
        if entity_id not in selected_ids(hass) or not permissions.check_entity(entity_id, POLICY_READ):
            raise web.HTTPNotFound()
        state = hass.states.get(entity_id)
        if state is None:
            raise web.HTTPNotFound()
        return state

    async def get(self, request, entity_id):
        state = self.selected_state(request, entity_id)
        return self.json(
            describe(request.app[KEY_HASS], state, request["hass_user"].permissions),
            headers={"Cache-Control": "no-store"},
        )

    async def post(self, request, entity_id):
        try:
            body = await request.json()
        except ValueError:
            return self.json({"error": "invalid_json"}, status_code=400)
        if not isinstance(body, dict) or not isinstance(body.get("action"), str):
            return self.json({"error": "expected_action"}, status_code=400)

        hass = request.app[KEY_HASS]
        state = self.selected_state(request, entity_id)
        permissions = request["hass_user"].permissions
        if not permissions.check_entity(entity_id, POLICY_CONTROL):
            return self.json({"error": "control_forbidden"}, status_code=403)
        if state.state == "unavailable":
            return self.json({"error": "unavailable"}, status_code=409)
        action = body["action"]
        if action not in describe(hass, state, permissions)["actions"]:
            return self.json({"error": "unsupported_action"}, status_code=400)
        try:
            data = parameters(state, action, body)
        except ValueError:
            return self.json({"error": "invalid_parameters"}, status_code=400)
        try:
            await hass.services.async_call(
                state.domain, service(action), {"entity_id": entity_id, **data},
                blocking=True, context=self.context(request),
            )
        except Unauthorized:
            return self.json({"error": "control_forbidden"}, status_code=403)
        except ServiceValidationError:
            return self.json({"error": "action_rejected"}, status_code=409)
        except HomeAssistantError:
            return self.json({"error": "action_failed"}, status_code=502)
        return await self.get(request, entity_id)
