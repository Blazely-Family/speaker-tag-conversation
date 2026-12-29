"""Pipeline nodes. Each module does one step of handling a message:

find_speaker -> tag_text -> rewrite_user_turn -> answer_hook
-> speak_reply       (the answer script handled it)
   or forward_to_agent (everything else; strip_reply_tag wraps it so a copied
                        tag is never spoken)

conversation.py wires them together in that order.
"""
