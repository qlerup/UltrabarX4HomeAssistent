"""Map capability-specific UltraBar commands to Home Assistant services."""

from homeassistant.components.cover import CoverEntityFeature
from homeassistant.components.light import brightness_supported, color_supported

POWER = ("turn_on", "turn_off", "toggle")
ACTIONS = {"light": POWER, "switch": POWER, "input_boolean": POWER,
           "button": ("press",), "input_button": ("press",), "scene": ("turn_on",)}
COVERS = {"open_cover": CoverEntityFeature.OPEN, "close_cover": CoverEntityFeature.CLOSE,
          "stop_cover": CoverEntityFeature.STOP, "set_cover_position": CoverEntityFeature.SET_POSITION}
PARAMETERS = {"set_brightness": ("brightness_pct", 0, 100), "set_color": ("rgb_color", 0, 255),
              "set_temperature": ("color_temp_kelvin", 1, 65535),
              "set_cover_position": ("position", 0, 100)}


def capabilities(state):
    attrs = state.attributes
    actions = list(ACTIONS.get(state.domain, ()))
    if state.domain == "light":
        modes = set(attrs.get("supported_color_modes") or [])
        if modes and brightness_supported(modes):
            actions.append("set_brightness")
        if modes and color_supported(modes):
            actions.append("set_color")
        if "color_temp" in modes and attrs.get("min_color_temp_kelvin") and attrs.get("max_color_temp_kelvin"):
            actions.append("set_temperature")
    if state.domain == "cover":
        features = attrs.get("supported_features", 0)
        actions.extend(key for key, flag in COVERS.items() if features & flag)
    return actions


def service(action):
    return "turn_on" if action in ("set_color", "set_brightness", "set_temperature") else action


def parameters(state, action, body):
    if action not in PARAMETERS:
        if set(body) != {"action"}:
            raise ValueError
        return {}
    key, low, high = PARAMETERS[action]
    if set(body) != {"action", key}:
        raise ValueError
    value = body[key]
    if key == "color_temp_kelvin":
        low, high = (state.attributes[k] for k in ("min_color_temp_kelvin", "max_color_temp_kelvin"))
    values = value if key == "rgb_color" else [value]
    if not isinstance(values, list) or len(values) != (3 if key == "rgb_color" else 1):
        raise ValueError
    if any(type(v) is not int or not low <= v <= high for v in values):
        raise ValueError
    return {key: value}
