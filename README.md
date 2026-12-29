# Speaker Tag Conversation

A Home Assistant conversation agent that puts the speaker's name in front of
each message, then hands the message to the agent you already use.

If a voice satellite also has a "who is talking" sensor (for example from a
speaker-recognition add-on), your assistant receives:

```
[Alex] what's on the calendar today?
```

instead of just the words. Every message carries its own tag, so when two
people share one device in the same conversation, the assistant can tell each
turn apart. When the device has a speaker sensor but nobody was recognised, the
tag is `[Unrecognised speaker]`. Messages from devices without a speaker sensor
(or typed in the app) pass through unchanged.

## Why a wrapper

- The tag rides in the user message, at the end of the prompt, so the
  assistant's system prompt stays the same every turn and a local model's
  prompt cache keeps working.
- No extra tool call: the assistant doesn't have to look anything up.
- If the assistant copies the tag at the start of its reply, it is removed
  before it is spoken.
- Streaming replies, tool calls and local quick commands still work, because the
  wrapper runs inside the voice pipeline's own chat log.

## Setup

1. Install with HACS (custom repository) and restart Home Assistant.
2. Settings > Devices & services > Add integration > **Speaker Tag Conversation**.
3. Pick the agent that should answer, and the speaker sensors. Each speaker
   sensor must belong to the same device as its voice satellite.
4. In your voice pipeline, set the conversation agent to the new Speaker Tag agent.
5. Add a line to your assistant's instructions, for example:
   "Each message starts with the speaker's name in square brackets. Use it to
   know who is talking. [Unrecognised speaker] means you don't know who it is."

Change the agent or sensors any time with **Configure**.

## Answers to questions the assistant asks first (optional)

Automations can have the assistant open a conversation with a question, using
`assist_satellite.start_conversation` (for example "The back door is open. Want
me to lock it?"). Counting on the model to call the right tool with the answer
is fragile, so you can pick an **answer script** in Configure instead.

In a conversation the assistant opened, every reply is first passed to that
script, which decides what it means and acts on it. The script is called with:

| Field | What it holds |
| --- | --- |
| `text` | What the person said (without the speaker tag) |
| `speaker` | The recognised name, `""` if unrecognised (left out without a speaker sensor) |
| `question` | The assistant's opening question |
| `last_assistant` | The assistant's latest line (for a follow-up such as "how long?") |
| `device_id`, `satellite_id`, `conversation_id` | Where it came from |

It should answer with a response such as
`{"speech": "Righto, I'll lock it in a moment.", "keep_listening": false}`.
That line is spoken straight back and written into the conversation history as
the assistant's reply, so the target agent isn't called at all for that turn
(one model call at most, made by your script). Set `keep_listening` to `true`
when the line asks something back ("How many minutes?"), so the microphone
stays open for the answer. No speech (or an error, or no reply within 6
seconds) means the message goes on to the target agent as usual. Conversations
the person started never reach the script.

Example script (a fixed rule; a real one can ask an AI Task to judge the reply
and word the line in one go):

```yaml
alias: Answer hook
mode: parallel
fields:
  text: {}
  question: {}
sequence:
  - variables:
      said_yes: "{{ text | lower is search('\\b(yes|yeah|sure)\\b') }}"
  - action: script.record_my_answer   # your own script that acts on it
    data:
      answer: "{{ 'yes' if said_yes else 'no' }}"
  - variables:
      result:
        speech: >-
          {{ 'Righto, I will do it now.' if said_yes
             else 'No worries, I will leave it.' }}
        keep_listening: false
  - stop: Done
    response_variable: result
```

## Layout

Each file does one job. A message flows through the nodes in this order:

| File | Job |
| --- | --- |
| `conversation.py` | The agent entity and its device. Wires the nodes below in order. |
| `nodes/find_speaker.py` | Finds the speaker sensor on the sending device and reads the name. |
| `nodes/tag_text.py` | Puts `[Name]` in front of the text. |
| `nodes/rewrite_user_turn.py` | Swaps the raw words in the chat log for the tagged words, so the history holds one tagged message per turn. |
| `nodes/answer_hook.py` | In a conversation the assistant opened, passes the answer to the answer script and returns its line (`speech`, `keep_listening`). |
| `nodes/speak_reply.py` | Says the script's line: writes it into the history as the assistant's reply and returns it, keeping the mic open if asked. The target agent is skipped. |
| `nodes/strip_reply_tag.py` | Wraps the forward step: if the assistant copies the tag (`[Alex] Sure...`), removes it from the live speech stream, the stored reply and the returned speech. |
| `nodes/forward_to_agent.py` | Runs the target agent in the same conversation and returns its answer. |
| `settings.py` | Reads the target agent, sensors and answer script from the config entry. |
| `config_flow.py` | Setup and Configure forms. |
| `const.py` | Config keys and the tag wording. |

## Tests

```
pip install -r requirements_test.txt
pytest
```
