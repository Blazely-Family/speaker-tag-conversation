"""Settings reader: one place that turns a config entry into typed settings.

Input: the config entry. Output: Settings(target_agent, speaker_sensors).
Configure (options) wins over the first-setup data.
"""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.config_entries import ConfigEntry

from .const import CONF_SPEAKER_SENSORS, CONF_TARGET_AGENT


@dataclass(frozen=True)
class Settings:
    """What the agent needs to run."""

    target_agent: str
    speaker_sensors: list[str]


def read_settings(entry: ConfigEntry) -> Settings:
    """Merge entry data with Configure options."""
    merged = {**entry.data, **entry.options}
    return Settings(
        target_agent=merged[CONF_TARGET_AGENT],
        speaker_sensors=list(merged.get(CONF_SPEAKER_SENSORS, [])),
    )
