"""Constants: config keys and fixed wording shared by every module."""

DOMAIN = "speaker_tag_conversation"

# Config entry keys (set in the config flow, editable in Configure).
CONF_TARGET_AGENT = "target_agent"  # conversation entity that does the real work
CONF_SPEAKER_SENSORS = "speaker_sensors"  # sensors that hold "who is talking"
CONF_ANSWER_SCRIPT = "answer_script"  # optional script that handles answers to questions the assistant asked first

# Tag put in front of every message. {speaker} is the name from the sensor.
TAG_FORMAT = "[{speaker}] {text}"

# Name used in the tag when a speaker sensor exists for the device but is empty.
UNKNOWN_SPEAKER = "Unrecognised speaker"

# How long the answer script may take before the message is passed on as is (seconds).
ANSWER_HOOK_TIMEOUT = 6

# How the answer script's note is added to the message for the assistant.
NOTE_FORMAT = "{text}\n(House note: {note})"
