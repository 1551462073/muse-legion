#!/usr/bin/env python3
"""React to a Feishu message and reply quoting it.

Usage: python3 reply.py <message_id> <text> [emoji_type]
Default emoji_type is "Get" (the Feishu "收到" reaction); falls back to "OK".
"""
import json
import sys

from common import api, tenant_token


def main() -> None:
    message_id, text = sys.argv[1], sys.argv[2]
    emoji = sys.argv[3] if len(sys.argv) > 3 else "Get"
    token = tenant_token()

    reaction = api(
        "POST",
        f"/im/v1/messages/{message_id}/reactions",
        {"reaction_type": {"emoji_type": emoji}},
        token,
    )
    if reaction.get("code") != 0 and emoji != "OK":
        reaction = api(
            "POST",
            f"/im/v1/messages/{message_id}/reactions",
            {"reaction_type": {"emoji_type": "OK"}},
            token,
        )
    print("reaction:", json.dumps(reaction, ensure_ascii=False))

    reply = api(
        "POST",
        f"/im/v1/messages/{message_id}/reply",
        {
            "msg_type": "text",
            "content": json.dumps({"text": text}, ensure_ascii=False),
            "reply_in_thread": False,
        },
        token,
    )
    print("reply:", json.dumps(reply, ensure_ascii=False))
    sys.exit(0 if reaction.get("code") == 0 and reply.get("code") == 0 else 1)


if __name__ == "__main__":
    main()
