"""Pipeline nodes. Each module does one step of handling a message:

find_speaker -> tag_text -> rewrite_user_turn -> forward_to_agent

conversation.py wires them together in that order.
"""
