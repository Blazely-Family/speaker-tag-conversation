"""Config and Configure (options) flow: pick the target agent, the speaker sensors
and (optionally) the answer script.

Inputs: user choices in the UI.
Outputs: entry.data on first setup, entry.options after Configure. The rest of
the integration reads settings through settings.read_settings(entry).
"""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.const import CONF_NAME
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import CONF_ANSWER_SCRIPT, CONF_SPEAKER_SENSORS, CONF_TARGET_AGENT, DOMAIN
from .settings import read_settings


def _schema(defaults: dict[str, Any], with_name: bool) -> vol.Schema:
    """Build the form: optional name, target agent, speaker sensors, answer script."""
    fields: dict[Any, Any] = {}
    if with_name:
        fields[vol.Required(CONF_NAME, default=defaults.get(CONF_NAME, "Speaker Tag"))] = str
    fields[vol.Required(CONF_TARGET_AGENT, default=defaults.get(CONF_TARGET_AGENT, vol.UNDEFINED))] = (
        selector.EntitySelector(selector.EntitySelectorConfig(domain="conversation"))
    )
    fields[vol.Optional(CONF_SPEAKER_SENSORS, default=defaults.get(CONF_SPEAKER_SENSORS, []))] = (
        selector.EntitySelector(selector.EntitySelectorConfig(domain="sensor", multiple=True))
    )
    answer_default = defaults.get(CONF_ANSWER_SCRIPT)
    fields[
        vol.Optional(CONF_ANSWER_SCRIPT, description={"suggested_value": answer_default} if answer_default else None)
    ] = selector.EntitySelector(selector.EntitySelectorConfig(domain="script"))
    return vol.Schema(fields)


class SpeakerTagConfigFlow(ConfigFlow, domain=DOMAIN):
    """First-time setup."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Ask for a name, the agent to forward to and the speaker sensors."""
        if user_input is not None:
            return self.async_create_entry(title=user_input[CONF_NAME], data=user_input)
        return self.async_show_form(step_id="user", data_schema=_schema({}, with_name=True))

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Configure button."""
        return SpeakerTagOptionsFlow()


class SpeakerTagOptionsFlow(OptionsFlow):
    """Configure: change the target agent or the speaker sensors later."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Show the same pickers, filled with the current settings."""
        if user_input is not None:
            return self.async_create_entry(data=user_input)
        current = read_settings(self.config_entry)
        defaults = {
            CONF_TARGET_AGENT: current.target_agent,
            CONF_SPEAKER_SENSORS: current.speaker_sensors,
            CONF_ANSWER_SCRIPT: current.answer_script,
        }
        return self.async_show_form(step_id="init", data_schema=_schema(defaults, with_name=False))
