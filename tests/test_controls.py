import unittest

from homeassistant.core import State
from custom_components.ultrabar.controls import capabilities, parameters, service


class CapabilityTests(unittest.TestCase):
    def test_rgb_brightness_and_white(self):
        state = State("light.desk", "on", {"supported_color_modes":["rgb","color_temp"],
                       "min_color_temp_kelvin":2700,"max_color_temp_kelvin":6500})
        for action, key, good, bad in [
            ("set_color","rgb_color",[40,100,255],[350,100,255]),
            ("set_temperature","color_temp_kelvin",4100,7000),
            ("set_brightness","brightness_pct",80,False),
        ]:
            self.assertIn(action,capabilities(state))
            self.assertEqual(service(action),"turn_on")
            self.assertEqual(parameters(state,action,{"action":action,key:good}),{key:good})
            with self.assertRaises(ValueError):
                parameters(state,action,{"action":action,key:bad})
        self.assertNotIn("set_color",capabilities(State("light.simple","off",{"supported_color_modes":["onoff"]})))

    def test_cover_features(self):
        state = State("cover.blind","open",{"supported_features":7})
        self.assertEqual(set(capabilities(state)),{"open_cover","close_cover","set_cover_position"})
        self.assertEqual(parameters(state,"set_cover_position",{"action":"set_cover_position","position":0}),{"position":0})
