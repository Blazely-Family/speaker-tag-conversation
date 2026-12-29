"""Node: let Home Assistant handle the answer to a question the assistant asked first.

Some automations open a conversation by having the assistant speak first
(assist_satellite.start_conversation), e.g. "The back door is open. Want me to
lock it?". Relying on the model to call the right tool with that answer is
fragile, so when an answer script is set in Configure this node calls it
directly with what was said, and the script decides what the answer means and
acts on it. Whatever note the script returns is handed to the assistant with
the message, so the assistant only has to put the outcome in its own words.

When:    only in conversations the assistant opened (its message came before
         any user message), and only if an answer script is configured.
         Every other conversation passes through untouched.
Inputs:  hass, the open chat log, the raw words, the speaker (or None/""),
         the ConversationInput, the answer script's entity id.
Output:  the note text from the script, or None to pass the message on as is
         (no script, not an assistant-opened conversation, the script returned
         no note, failed, or took longer than ANSWER_HOOK_TIMEOUT).

The script is called with these fields:
  text            what the person said (raw, without the speaker tag)
  speaker         recognised name, "" if unrecognised, absent if no sensor
  question        the assistant's opening question
  last_assistant  the assistant's most recent line (e.g. a follow-up "how long?")
  device_id, satellite_id, conversation_id
and should answer with a response {note: "..."} (empty or missing = no note).
"""

from __future__ import annotations

import asyncio
import logging

from homeassistant.components import conversation
from homeassistant.core import HomeAssistant

from ..const import ANSWER_HOOK_TIMEOUT

_LOGGER = logging.getLogger(__name__)


def opening_question(chat_log: conversation.ChatLog) -> str | None:
    """Return the assistant's first line if it spoke before any user message, else None."""
    for item in chat_log.content:
        if item.role == "user":
            return None
        if item.role == "assistant" and isinstance(item, conversation.AssistantContent) and item.content:
            return item.content
    return None


def last_assistant_line(chat_log: conversation.ChatLog) -> str:
    """Return the newest assistant text in the log ("" if none)."""
    for item in reversed(chat_log.content):
        if item.role == "assistant" and isinstance(item, conversation.AssistantContent) and item.content:
            return item.content
    return ""


async def run_answer_hook(
    hass: HomeAssistant,
    chat_log: conversation.ChatLog,
    raw_text: str,
    speaker: str | None,
    user_input: conversation.ConversationInput,
    answer_script: str | None,
) -> str | None:
    """Call the answer script for an assistant-opened conversation and return its note."""
    if not answer_script or not answer_script.startswith("script."):
        return None
    question = opening_question(chat_log)
    if question is None:
        return None
    fields = {
        "text": raw_text,
        "question": question,
        "last_assistant": last_assistant_line(chat_log),
        "device_id": user_input.device_id or "",
        "satellite_id": user_input.satellite_id or "",
        "conversation_id": chat_log.conversation_id,
    }
    if speaker is not None:
        fields["speaker"] = speaker
    try:
        async with asyncio.timeout(ANSWER_HOOK_TIMEOUT):
            response = await hass.services.async_call(
                "script",
                answer_script.split(".", 1)[1],
                fields,
                blocking=True,
                context=user_input.context,
                return_response=True,
            )
    except Exception:  # noqa: BLE001 - a broken script must never break the conversation
        _LOGGER.warning("Answer script %s failed; passing the message on as is", answer_script, exc_info=True)
        return None
    note = (response or {}).get("note") if isinstance(response, dict) else None
    return str(note).strip() or None if note else None
