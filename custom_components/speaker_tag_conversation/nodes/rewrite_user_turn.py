"""Node: swap the newest user message in the chat log for the tagged one.

Why: the voice pipeline writes the raw words to the chat log before calling us.
If we only passed tagged text on, the target agent would add it as a SECOND user
message. Replacing it keeps one user message per turn, and keeps the tag in the
history so later turns still show who said what.

Inputs:  the open chat log, the raw text, the tagged text.
Output:  none (chat log changed in place). Does nothing if the newest entry is
         not the raw user message.
"""

from __future__ import annotations

from homeassistant.components.conversation import ChatLog, UserContent


def rewrite_user_turn(chat_log: ChatLog, raw_text: str, tagged_text: str) -> None:
    """Replace the last user content when it holds the raw text."""
    if raw_text == tagged_text or not chat_log.content:
        return
    last = chat_log.content[-1]
    if last.role != "user" or last.content != raw_text:
        return
    chat_log.content[-1] = UserContent(content=tagged_text, attachments=last.attachments)
