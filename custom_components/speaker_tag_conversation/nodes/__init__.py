"""Pipeline nodes. Each module does one step of handling a message:

find_speaker -> tag_text -> answer_hook -> add_note -> rewrite_user_turn
-> forward_to_agent
(strip_reply_tag wraps forward_to_agent so a copied tag is never spoken)

conversation.py wires them together in that order.
"""
