"""Node: answer the person directly with the answer script's line.

When the answer script has already judged the reply and written what the
assistant should say, there is nothing left for the target agent to do, so we
skip it. The line is written into the same chat log as an assistant turn, so
the conversation history reads exactly as if the assistant had answered
(person's words, then her reply), and later turns still see it.

Inputs:  the open chat log, the ConversationInput, our own agent id, the
         HookReply from answer_hook.
Output:  a ConversationResult that speaks the line and keeps the microphone
         open only when the script said so (keep_listening).
"""

from __future__ import annotations

from homeassistant.components import conversation
from homeassistant.helpers import intent

from .answer_hook import HookReply


def speak_reply(
    chat_log: conversation.ChatLog,
    user_input: conversation.ConversationInput,
    agent_id: str,
    reply: HookReply,
) -> conversation.ConversationResult:
    """Log the line as the assistant's turn and return it as the spoken answer."""
    chat_log.async_add_assistant_content_without_tools(
        conversation.AssistantContent(agent_id=agent_id, content=reply.speech)
    )
    response = intent.IntentResponse(language=user_input.language)
    response.async_set_speech(reply.speech)
    return conversation.ConversationResult(
        response=response,
        conversation_id=chat_log.conversation_id,
        continue_conversation=reply.keep_listening,
    )
