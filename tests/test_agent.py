"""End-to-end: a message through the agent reaches the target agent tagged, once."""

from homeassistant.components import conversation
from homeassistant.components.conversation.chat_log import current_chat_log
from homeassistant.core import Context, HomeAssistant
from homeassistant.setup import async_setup_component
from homeassistant.helpers import device_registry as dr, entity_registry as er, intent
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.speaker_tag_conversation.const import (
    CONF_SPEAKER_SENSORS,
    CONF_TARGET_AGENT,
    DOMAIN,
)


class RecordingAgent(conversation.AbstractConversationAgent):
    """Stand-in target agent: remembers what it got and what the chat log held."""

    def __init__(self, reply: str = "ok") -> None:
        self.reply = reply
        self.texts: list[str] = []
        self.user_turns: list[list[str]] = []

    @property
    def supported_languages(self):
        return "*"

    async def async_process(self, user_input):
        self.texts.append(user_input.text)
        log = current_chat_log.get()
        self.user_turns.append([c.content for c in log.content if c.role == "user"])
        self.assistant_turns = [c.content for c in log.content if c.role == "assistant"]
        log.async_add_assistant_content_without_tools(
            conversation.AssistantContent(agent_id="test", content=self.reply)
        )
        response = intent.IntentResponse(language=user_input.language)
        response.async_set_speech(self.reply)
        return conversation.ConversationResult(response=response, conversation_id=user_input.conversation_id)


async def test_message_is_tagged_once(hass: HomeAssistant) -> None:
    assert await async_setup_component(hass, "homeassistant", {})
    assert await async_setup_component(hass, "conversation", {})
    target_entry = MockConfigEntry(domain="test")
    target_entry.add_to_hass(hass)
    target = RecordingAgent(reply="[Alex] ok")
    conversation.async_set_agent(hass, target_entry, target)

    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=target_entry.entry_id, identifiers={("test", "kiosk")}
    )
    er.async_get(hass).async_get_or_create(
        "sensor", "test", "speaker", device_id=device.id, suggested_object_id="kiosk_speaker"
    )
    hass.states.async_set("sensor.kiosk_speaker", "Alex")

    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Speaker Tag",
        data={
            "name": "Speaker Tag",
            CONF_TARGET_AGENT: target_entry.entry_id,
            CONF_SPEAKER_SENSORS: ["sensor.kiosk_speaker"],
        },
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    agent_id = er.async_get(hass).async_get_entity_id("conversation", DOMAIN, entry.entry_id)
    assert agent_id

    result = await conversation.async_converse(
        hass, "what's on today", None, Context(), agent_id=agent_id, device_id=device.id
    )
    # The stand-in copies the tag; the reply and history come back without it.
    assert result.response.speech["plain"]["speech"] == "ok"
    assert target.texts == ["[Alex] what's on today"]
    assert target.user_turns == [["[Alex] what's on today"]]

    # Second person, same conversation: earlier turn keeps its own tag.
    hass.states.async_set("sensor.kiosk_speaker", "")
    await conversation.async_converse(
        hass, "and tomorrow", result.conversation_id, Context(), agent_id=agent_id, device_id=device.id
    )
    assert target.texts[-1] == "[Unrecognised speaker] and tomorrow"
    assert target.user_turns[-1] == ["[Alex] what's on today", "[Unrecognised speaker] and tomorrow"]
    # The first reply was stored without the tag it copied.
    assert target.assistant_turns == ["ok"]

    # No device (typed in the app): passed on unchanged.
    await conversation.async_converse(hass, "hi", None, Context(), agent_id=agent_id)
    assert target.texts[-1] == "hi"

