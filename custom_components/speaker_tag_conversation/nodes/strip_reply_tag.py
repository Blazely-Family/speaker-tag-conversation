"""Node: stop the assistant saying a speaker tag out loud.

Models tend to copy the format they see, so after "[Alex] what's on?" a reply
can start with "[Alex] ...". This node removes such a leading tag:

- live, from the streamed reply deltas the voice pipeline turns into speech
  (ReplyTagFilter wraps the chat log's delta listener while the target runs);
- afterwards, from the reply stored in the chat log (so the history doesn't
  teach the model to keep doing it) and from the returned speech.

Inputs:  the open chat log (and, at the end, the ConversationResult).
Output:  none for the filter (it forwards cleaned deltas); clean_turn changes
         the chat log and result in place.
"""

from __future__ import annotations

import dataclasses
import re
from collections.abc import Callable

from homeassistant.components import conversation

# A leading "[anything short]" plus the spaces after it.
_TAG = re.compile(r"^\s*\[[^\]\n]{1,40}\]\s*")
# Longest text we hold back while waiting to see if a tag closes.
_MAX_HOLD = 45


def strip_tag(text: str | None) -> str | None:
    """Remove one leading speaker tag from text."""
    if not text:
        return text
    return _TAG.sub("", text, count=1)


class ReplyTagFilter:
    """Delta listener wrapper that drops a leading tag from each assistant message."""

    def __init__(self, chat_log: conversation.ChatLog) -> None:
        """Wrap the chat log's current listener (does nothing if it has none)."""
        self._chat_log = chat_log
        self._inner: Callable[[conversation.ChatLog, dict], None] | None = chat_log.delta_listener
        self._role: str | None = None
        self._held = ""  # assistant text held back while it might be a tag
        self._deciding = False  # True at the start of an assistant message

    def __enter__(self) -> ReplyTagFilter:
        """Start filtering."""
        if self._inner is not None:
            self._chat_log.delta_listener = self._on_delta
        return self

    def __exit__(self, *exc: object) -> None:
        """Send anything still held back and put the original listener back."""
        if self._inner is not None:
            self._flush()
            self._chat_log.delta_listener = self._inner

    def _on_delta(self, chat_log: conversation.ChatLog, delta: dict) -> None:
        """Pass each delta on, minus a leading tag at the start of assistant text."""
        assert self._inner is not None
        if role := delta.get("role"):
            self._flush()
            self._role = role
            self._deciding = role == "assistant"
        content = delta.get("content")
        if self._role != "assistant" or not self._deciding or not content:
            self._inner(chat_log, delta)
            return
        self._held += content
        rest = {k: v for k, v in delta.items() if k != "content"}
        decided = self._decide()
        if decided is None:
            if rest:
                self._inner(chat_log, rest)
            return
        if decided:
            rest["content"] = decided
        if rest:
            self._inner(chat_log, rest)

    def _decide(self) -> str | None:
        """Return text to send once we know if there's a tag, or None to keep holding."""
        stripped = self._held.lstrip()
        if not stripped:
            return None
        if stripped[0] != "[":
            return self._release(self._held)
        if match := _TAG.match(self._held):
            if match.end() < len(self._held) or len(self._held) >= _MAX_HOLD:
                return self._release(self._held[match.end():])
            return None  # tag closed but nothing after it yet: keep holding
        if "]" in stripped or "\n" in stripped or len(self._held) >= _MAX_HOLD:
            return self._release(self._held)  # not a tag after all
        return None

    def _release(self, text: str) -> str:
        """Stop holding for this message and return what to send."""
        self._held = ""
        self._deciding = False
        return text

    def _flush(self) -> None:
        """Send held-back text (minus a complete tag) before moving on."""
        if self._held and self._inner is not None:
            text = strip_tag(self._held) or ""
            self._held = ""
            if text:
                self._inner(self._chat_log, {"content": text})
        self._deciding = False


def clean_turn(
    chat_log: conversation.ChatLog,
    start: int,
    result: conversation.ConversationResult,
) -> None:
    """Strip a leading tag from assistant replies added since index start, and from the result."""
    for index in range(start, len(chat_log.content)):
        item = chat_log.content[index]
        if isinstance(item, conversation.AssistantContent) and item.content:
            cleaned = strip_tag(item.content)
            if cleaned != item.content:
                chat_log.content[index] = dataclasses.replace(item, content=cleaned)
    plain = result.response.speech.get("plain")
    if plain and plain.get("speech"):
        plain["speech"] = strip_tag(plain["speech"])
