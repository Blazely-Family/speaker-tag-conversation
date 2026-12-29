# Speaker Tag Conversation

A Home Assistant conversation agent that tells another agent who is speaking.

It sits in front of the agent you already use. When a voice satellite or other
device sends it a message, it looks up who is speaking, adds their name to the
message (for example `[Alex] turn on the lights`), and passes it on to the
agent you picked. The reply comes back unchanged.

Status: early development. Install and setup steps will follow.

## Licence

MIT, see [LICENSE](LICENSE).