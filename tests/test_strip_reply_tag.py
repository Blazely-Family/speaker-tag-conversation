"""Tests for the node that keeps a copied speaker tag out of the reply."""

from homeassistant.components.conversation import ChatLog
from homeassistant.core import HomeAssistant

from custom_components.speaker_tag_conversation.nodes.strip_reply_tag import (
    ReplyTagFilter,
    strip_tag,
)


def test_strip_tag() -> None:
    assert strip_tag("[Alex] Your name is Alex.") == "Your name is Alex."
    assert strip_tag("  [Unrecognised speaker] Not sure.") == "Not sure."
    assert strip_tag("Your name is Alex.") == "Your name is Alex."
    assert strip_tag("It's [maybe] fine") == "It's [maybe] fine"
    assert strip_tag(None) is None


def _run(hass: HomeAssistant, deltas: list[dict]) -> str:
    """Feed deltas through the filter and return the assistant text the listener got."""
    log = ChatLog(hass, "abc")
    seen: list[dict] = []
    log.delta_listener = lambda _log, delta: seen.append(delta)
    with ReplyTagFilter(log):
        for delta in deltas:
            log.delta_listener(log, delta)
    assert log.delta_listener is not None and log.delta_listener.__name__ == "<lambda>"
    return "".join(d.get("content", "") for d in seen)


async def test_filter_drops_split_tag(hass: HomeAssistant) -> None:
    text = _run(
        hass,
        [{"role": "assistant"}, {"content": "[Al"}, {"content": "ex] "}, {"content": "Your name"}, {"content": " is Alex."}],
    )
    assert text == "Your name is Alex."


async def test_filter_keeps_plain_reply(hass: HomeAssistant) -> None:
    text = _run(hass, [{"role": "assistant", "content": "Sure, "}, {"content": "done."}])
    assert text == "Sure, done."


async def test_filter_flushes_tag_only_reply_at_end(hass: HomeAssistant) -> None:
    assert _run(hass, [{"role": "assistant"}, {"content": "[Alex] "}]) == ""
    assert _run(hass, [{"role": "assistant"}, {"content": "[not closed"}]) == "[not closed"


async def test_filter_only_first_tag_of_each_message(hass: HomeAssistant) -> None:
    text = _run(
        hass,
        [
            {"role": "assistant", "content": "[Alex] Checking."},
            {"role": "tool_result", "tool_name": "x"},
            {"role": "assistant"},
            {"content": "[Alex] It's [sunny]."},
        ],
    )
    assert text == "Checking.It's [sunny]."
