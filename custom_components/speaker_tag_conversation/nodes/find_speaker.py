"""Node: find who is talking on the device that sent the message.

Inputs:  hass, device_id of the voice satellite (or None), the configured speaker sensors.
Output:  None   -> no speaker sensor belongs to that device (leave the message alone)
         ""     -> the device has a sensor but nobody was recognised
         "Name" -> the recognised speaker's name
"""

from __future__ import annotations

from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

_EMPTY_STATES = {"", STATE_UNKNOWN, STATE_UNAVAILABLE}


def find_speaker(
    hass: HomeAssistant, device_id: str | None, speaker_sensors: list[str]
) -> str | None:
    """Return the speaker name for this device, "" if unrecognised, None if not tracked."""
    if not device_id:
        return None
    registry = er.async_get(hass)
    for entity_id in speaker_sensors:
        entry = registry.async_get(entity_id)
        if entry is None or entry.device_id != device_id:
            continue
        state = hass.states.get(entity_id)
        if state is None or state.state.strip() in _EMPTY_STATES:
            return ""
        return state.state.strip()
    return None
