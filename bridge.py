#!/usr/bin/env python3
"""Feishu long-connection receiver (muse001).

Flow: message -> archive.jsonl (write-ahead, fsync) -> inbox/<id>.json
(atomic rename) -> hook wakes Muse -> reply.py answers -> inbox file deleted.
Credentials from .env via common.load_env(); never hardcode them.
Requires: pip install lark-oapi. Run under run.sh supervisor.
"""
import json
import os
import re
import time

import lark_oapi as lark
from lark_oapi.api.im.v1 import P2ImMessageReceiveV1

from common import BASE, load_env

INBOX = BASE / "inbox"
SEEN = BASE / "seen_ids.txt"
ARCHIVE = BASE / "archive.jsonl"


def _append_fsync(path, line: str) -> None:
    with path.open("a") as f:
        f.write(line + "\n")
        f.flush()
        os.fsync(f.fileno())


def on_message(event: P2ImMessageReceiveV1) -> None:
    msg = event.event.message
    if SEEN.exists() and msg.message_id in SEEN.read_text().splitlines():
        return
    try:
        content = json.loads(msg.content or "{}")
    except json.JSONDecodeError:
        content = {}
    record = {
        "message_id": msg.message_id,
        "chat_id": msg.chat_id,
        "chat_type": msg.chat_type,
        "message_type": msg.message_type,
        "text": re.sub(r"@_user_\d+\s*", "", content.get("text", "")).strip(),
        "content": content,
        "sender_open_id": event.event.sender.sender_id.open_id,
        "received_at": int(time.time()),
    }
    INBOX.mkdir(exist_ok=True)
    _append_fsync(ARCHIVE, json.dumps(record, ensure_ascii=False))
    tmp = INBOX / f".{msg.message_id}.tmp"
    tmp.write_text(json.dumps(record, ensure_ascii=False, indent=2))
    tmp.rename(INBOX / f"{msg.message_id}.json")
    _append_fsync(SEEN, msg.message_id)


def main() -> None:
    load_env()
    # Muse VM egress goes through a proxy; the Lark SDK disables env proxy
    # discovery for its websocket, so re-enable it explicitly.
    import lark_oapi.ws.client as ws_client

    _orig_kwargs = ws_client._ws_connect_kwargs

    def _proxied_kwargs(connection_headers=None):
        kwargs = _orig_kwargs(connection_headers)
        proxy = os.environ.get("https_proxy") or os.environ.get("HTTPS_PROXY")
        if proxy:
            kwargs["proxy"] = proxy
        return kwargs

    ws_client._ws_connect_kwargs = _proxied_kwargs

    handler = (
        lark.EventDispatcherHandler.builder("", "")
        .register_p2_im_message_receive_v1(on_message)
        .build()
    )
    client = lark.ws.Client(
        os.environ["FEISHU_APP_ID"],
        os.environ["FEISHU_APP_SECRET"],
        event_handler=handler,
        log_level=lark.LogLevel.WARNING,
    )
    (BASE / "heartbeat").write_text(str(int(time.time())))
    client.start()


if __name__ == "__main__":
    main()
