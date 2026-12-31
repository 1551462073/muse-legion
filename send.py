#!/usr/bin/env python3
"""Send a plain text message to a Feishu chat.

Usage: python3 send.py <chat_id> <text>
Prefer reply.py when answering a specific message (reaction + quote).
"""
import json
import sys

from common import api, tenant_token


def main() -> None:
    chat_id, text = sys.argv[1], sys.argv[2]
    resp = api(
        "POST",
        "/im/v1/messages?receive_id_type=chat_id",
        {
            "receive_id": chat_id,
            "msg_type": "text",
            "content": json.dumps({"text": text}, ensure_ascii=False),
        },
        tenant_token(),
    )
    print(json.dumps(resp, ensure_ascii=False))
    sys.exit(0 if resp.get("code") == 0 else 1)


if __name__ == "__main__":
    main()
