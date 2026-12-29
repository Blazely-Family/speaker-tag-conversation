"""answer_hook + add_note: answers to a question the assistant asked first go to the answer script."""

from types import SimpleNamespace

from homeassistant.components import conversation
from homeassistant.core import Context, HomeAssistant, ServiceCall, SupportsResponse

from custom_components.speaker_tag_conversation.nodes.add_note import add_note
from custom_components.speaker_tag_conversation.nodes.answer_hook import (
    last_assistant_line,
    opening_question,
    run_answer_hook,
)

QUESTION = "The back door is open. Want me to lock it?"


def _log(*items):
    return SimpleNamespace(content=list(items), conversation_id="conv-1")


def _system():
    return conversation.SystemContent(content="You are a helpful assistant.")


def _assistant(text):
    return conversation.AssistantContent(agent_id="test", content=text)


def _user(text):
    return conversation.UserContent(content=text)


def _input(text="yes please"):
    return conversation.ConversationInput(
        text=text,
        context=Context(),
        conversation_id="conv-1",
        device_id="dev-1",
        satellite_id="assist_satellite.kiosk",
        language="en",
        agent_id="conversation.tag",
    )


def _register(hass: HomeAssistant, reply):
    calls: list[dict] = []

    async def handler(call: ServiceCall):
        calls.append(dict(call.data))
        if isinstance(reply, Exception):
            raise reply
        return reply

    hass.services.async_register("script", "answer", handler, supports_response=SupportsResponse.OPTIONAL)
    return calls


def test_opening_question_only_when_assistant_spoke_first() -> None:
    assert opening_question(_log(_system(), _assistant(QUESTION), _user("yes"))) == QUESTION
    assert opening_question(_log(_system(), _user("hi"), _assistant("hello"))) is None
    assert opening_question(_log(_system(), _user("hi"))) is None
    # A follow-up turn in a conversation the assistant opened still counts.
    log = _log(_system(), _assistant(QUESTION), _user("later"), _assistant("How long?"), _user("20 minutes"))
    assert opening_question(log) == QUESTION
    assert last_assistant_line(log) == "How long?"


def test_add_note() -> None:
    assert add_note("[Alex] yes", None) == "[Alex] yes"
    assert add_note("[Alex] yes", "Recorded as yes.") == "[Alex] yes\n(House note: Recorded as yes.)"


async def test_hook_calls_script_and_returns_note(hass: HomeAssistant) -> None:
    calls = _register(hass, {"note": "Recorded as yes. Confirm you'll lock it."})
    log = _log(_system(), _assistant(QUESTION), _user("yes please"))
    note = await run_answer_hook(hass, log, "yes please", "Alex", _input(), "script.answer")
    assert note == "Recorded as yes. Confirm you'll lock it."
    assert calls == [
        {
            "text": "yes please",
            "question": QUESTION,
            "last_assistant": QUESTION,
            "device_id": "dev-1",
            "satellite_id": "assist_satellite.kiosk",
            "conversation_id": "conv-1",
            "speaker": "Alex",
        }
    ]


async def test_hook_leaves_ordinary_chat_alone(hass: HomeAssistant) -> None:
    calls = _register(hass, {"note": "should not be used"})
    log = _log(_system(), _user("what's the time"))
    assert await run_answer_hook(hass, log, "what's the time", None, _input(), "script.answer") is None
    assert calls == []


async def test_hook_off_without_script(hass: HomeAssistant) -> None:
    calls = _register(hass, {"note": "x"})
    log = _log(_system(), _assistant(QUESTION), _user("yes"))
    assert await run_answer_hook(hass, log, "yes", None, _input(), None) is None
    assert calls == []


async def test_hook_empty_note_or_failure_passes_through(hass: HomeAssistant) -> None:
    log = _log(_system(), _assistant(QUESTION), _user("yes"))
    _register(hass, {"note": ""})
    assert await run_answer_hook(hass, log, "yes", None, _input(), "script.answer") is None
    hass.services.async_remove("script", "answer")
    _register(hass, RuntimeError("boom"))
    assert await run_answer_hook(hass, log, "yes", None, _input(), "script.answer") is None
    # A script that doesn't exist must not break the conversation either.
    assert await run_answer_hook(hass, log, "yes", None, _input(), "script.missing") is None
