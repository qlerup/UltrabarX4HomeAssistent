import unittest
from unittest.mock import Mock

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import State

from custom_components.ultrabar import describe, selected_ids


class CatalogTests(unittest.TestCase):
    def test_exclusion_overrides_domain_and_individual_inclusion(self):
        hass = Mock()
        hass.config_entries.async_entries.return_value = [Mock(
            state=ConfigEntryState.LOADED,
            options={"domains": ["light"], "include_entities": ["light.b", "switch.c"],
                     "exclude_entities": ["light.b"]},
        )]
        hass.states.async_entity_ids.return_value = ["light.a", "light.b"]
        self.assertEqual(selected_ids(hass), {"light.a", "switch.c"})

    def test_actions_respect_availability_and_permissions(self):
        hass, permissions = Mock(), Mock()
        hass.services.has_service.return_value = True
        for state, allowed, actions in [
            ("off", True, ["turn_on", "turn_off", "toggle"]),
            ("on", False, []),
            ("unavailable", True, []),
        ]:
            with self.subTest(state=state, allowed=allowed):
                permissions.check_entity.return_value = allowed
                entity = describe(hass, State("light.test", state), permissions)
                self.assertEqual(entity["state"], state)
                self.assertEqual(entity["actions"], actions)
