"""Node: add the answer script's note to the message the assistant receives.

The note rides at the end of the user message, so the assistant's system
prompt stays the same and a local model's prompt cache keeps working.

Inputs:  the (tagged) text, the note from answer_hook (or None).
Output:  the text with "(House note: ...)" appended, or the text unchanged.
"""

from __future__ import annotations

from ..const import NOTE_FORMAT


def add_note(text: str, note: str | None) -> str:
    """Return text plus the note line, or text unchanged when there is no note."""
    if not note:
        return text
    return NOTE_FORMAT.format(text=text, note=note)
