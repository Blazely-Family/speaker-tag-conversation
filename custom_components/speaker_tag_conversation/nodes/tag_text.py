"""Node: put the speaker tag in front of the message text.

Inputs:  the message text, the result of find_speaker.
Output:  the text to send on. Unchanged when find_speaker returned None.
"""

from __future__ import annotations

from ..const import TAG_FORMAT, UNKNOWN_SPEAKER


def tag_text(text: str, speaker: str | None) -> str:
    """Return "[Name] text", "[Unrecognised speaker] text", or text unchanged."""
    if speaker is None:
        return text
    return TAG_FORMAT.format(speaker=speaker or UNKNOWN_SPEAKER, text=text)
