"""Node: hand the (tagged) message to the target agent and return its answer.

Inputs:  hass, the original ConversationInput, the open chat log, the text to
         send, the target agent id.
Output:  the target agent's ConversationResult, carrying our conversation id.

The call runs inside our open chat log, so the target agent writes into the same
log and the voice pipeline's live listener still streams its reply to speech.
"""

from __future__ import annotations

from homeassistant.components import conversation
from homeassistant.core import HomeAssistant


async def forward_to_agent(
    hass: HomeAssistant,
    user_input: conversation.ConversationInput,
    chat_log: conversation.ChatLog,
    text: str,
    target_agent: str,
) -> conversation.ConversationResult:
    """Run the target agent with the same conversation, device and context."""
    # The chat log's id is the real one, even when the caller sent none.
    result = await conversation.async_converse(
        hass=hass,
        text=text,
        conversation_id=chat_log.conversation_id,
        context=user_input.context,
        language=user_input.language,
        agent_id=target_agent,
        device_id=user_input.device_id,
        satellite_id=user_input.satellite_id,
        extra_system_prompt=user_input.extra_system_prompt,
    )
    result.conversation_id = chat_log.conversation_id
    return result
