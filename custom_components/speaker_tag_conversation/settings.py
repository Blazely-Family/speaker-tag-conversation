"""Settings reader: one place that turns a config entry into typed settings.

Input: the config entry. Output: Settings(target_agent, speaker_sensors, answer_script).
Configure (options) wins over the first-setup data.
"""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.config_entries import ConfigEntry

from .const import CONF_ANSWER_SCRIPT, CONF_SPEAKER_SENSORS, CONF_TARGET_AGENT


@dataclass(frozen=True)
class Settings:
    """What the agent needs to run."""

    target_agent: str
    speaker_sensors: list[str]
    answer_script: str | None = None


def read_settings(entry: ConfigEntry) -> Settings:
    """Merge entry data with Configure options."""
    merged = {**entry.data, **entry.options}
    return Settings(
        target_agent=merged[CONF_TARGET_AGENT],
        speaker_sensors=list(merged.get(CONF_SPEAKER_SENSORS, [])),
        answer_script=merged.get(CONF_ANSWER_SCRIPT) or None,
    )
