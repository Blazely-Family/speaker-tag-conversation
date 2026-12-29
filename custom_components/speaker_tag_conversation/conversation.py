"""Conversation entity: the agent you pick in a voice pipeline.

Wiring only. For each message it runs the nodes in order:
  find_speaker -> tag_text -> answer_hook -> add_note -> rewrite_user_turn
  -> forward_to_agent
(wrapped by strip_reply_tag so the tag is never spoken back) and returns the
target agent's answer. It has its own device.
"""

from __future__ import annotations

from typing import Literal

from homeassistant.components import conversation
from homeassistant.components.conversation import ConversationEntityFeature
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import MATCH_ALL
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import DOMAIN
from .nodes.add_note import add_note
from .nodes.answer_hook import run_answer_hook
from .nodes.find_speaker import find_speaker
from .nodes.forward_to_agent import forward_to_agent
from .nodes.rewrite_user_turn import rewrite_user_turn
from .nodes.strip_reply_tag import ReplyTagFilter, clean_turn
from .nodes.tag_text import tag_text
from .settings import read_settings


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add one agent per config entry."""
    async_add_entities([SpeakerTagAgent(entry)])


class SpeakerTagAgent(conversation.ConversationEntity):
    """Tags each message with the speaker, then passes it to the target agent."""

    _attr_has_entity_name = True
    _attr_name = None

    def __init__(self, entry: ConfigEntry) -> None:
        """Set up names and the device."""
        self._entry = entry
        self._attr_unique_id = entry.entry_id
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            entry_type=DeviceEntryType.SERVICE,
        )

    @property
    def supported_languages(self) -> list[str] | Literal["*"]:
        """Any language: the target agent decides."""
        return MATCH_ALL

    @property
    def supported_features(self) -> ConversationEntityFeature:
        """Copy the target's features, so the pipeline treats us like it (e.g. device control)."""
        state = self.hass.states.get(read_settings(self._entry).target_agent)
        return ConversationEntityFeature(state.attributes.get("supported_features", 0) if state else 0)

    async def _async_handle_message(
        self,
        user_input: conversation.ConversationInput,
        chat_log: conversation.ChatLog,
    ) -> conversation.ConversationResult:
        """Run the node pipeline for one message."""
        settings = read_settings(self._entry)
        speaker = find_speaker(self.hass, user_input.device_id, settings.speaker_sensors)
        note = await run_answer_hook(
            self.hass, chat_log, user_input.text, speaker, user_input, settings.answer_script
        )
        text = add_note(tag_text(user_input.text, speaker), note)
        rewrite_user_turn(chat_log, user_input.text, text)
        if speaker is None:
            return await forward_to_agent(self.hass, user_input, chat_log, text, settings.target_agent)
        start = len(chat_log.content)
        with ReplyTagFilter(chat_log):
            result = await forward_to_agent(self.hass, user_input, chat_log, text, settings.target_agent)
        clean_turn(chat_log, start, result)
        return result
