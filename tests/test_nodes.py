"""Unit tests for the single-step nodes."""

from homeassistant.components.conversation import ChatLog, UserContent
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.speaker_tag_conversation.nodes.find_speaker import find_speaker
from custom_components.speaker_tag_conversation.nodes.rewrite_user_turn import rewrite_user_turn
from custom_components.speaker_tag_conversation.nodes.tag_text import tag_text


def test_tag_text() -> None:
    assert tag_text("turn it up", "Alex") == "[Alex] turn it up"
    assert tag_text("turn it up", "") == "[Unrecognised speaker] turn it up"
    assert tag_text("turn it up", None) == "turn it up"


async def test_find_speaker(hass: HomeAssistant) -> None:
    source = MockConfigEntry(domain="test")
    source.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=source.entry_id, identifiers={("test", "kiosk-1")}
    )
    other = dr.async_get(hass).async_get_or_create(
        config_entry_id=source.entry_id, identifiers={("test", "kiosk-2")}
    )
    er.async_get(hass).async_get_or_create(
        "sensor", "test", "speaker-1", device_id=device.id, suggested_object_id="kiosk_speaker"
    )
    sensors = ["sensor.kiosk_speaker"]

    hass.states.async_set("sensor.kiosk_speaker", "Alex")
    assert find_speaker(hass, device.id, sensors) == "Alex"
    hass.states.async_set("sensor.kiosk_speaker", "")
    assert find_speaker(hass, device.id, sensors) == ""
    hass.states.async_set("sensor.kiosk_speaker", "unknown")
    assert find_speaker(hass, device.id, sensors) == ""
    assert find_speaker(hass, other.id, sensors) is None
    assert find_speaker(hass, None, sensors) is None


async def test_rewrite_user_turn(hass: HomeAssistant) -> None:
    log = ChatLog(hass, "abc")
    log.content.append(UserContent(content="hello"))
    rewrite_user_turn(log, "hello", "[Alex] hello")
    assert [c.content for c in log.content if c.role == "user"] == ["[Alex] hello"]
    # A newest entry that isn't the raw text is left alone.
    rewrite_user_turn(log, "hello", "[Sam] hello")
    assert log.content[-1].content == "[Alex] hello"
