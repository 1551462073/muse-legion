#!/usr/bin/env python3
"""Hourly sync to Feishu wiki 「museai」, split by conversation:

- Shared-memory snapshot -> main doc (only when SHARED_MEMORY.md changed)
- Conversation records -> one wiki doc per chat_id
  (title: 沟通记录-<单聊/群聊>-<chat_id后6位>), created on first record.

State in sync_state.json: doc_id (main), synced_lines, shared_hash,
chat_docs {chat_id: doc_id}. Exit 2 if a scope is missing, 1 otherwise.
"""
import hashlib
import json
import sys
from datetime import datetime

from common import BASE, api, tenant_token

STATE = BASE / "sync_state.json"
WIKI = BASE / "wiki_state.json"
SCOPE_DENIED = 99991672


def text_block(text: str, block_type: int = 2) -> dict:
    key = {2: "text", 4: "heading2", 5: "heading3"}[block_type]
    return {
        "block_type": block_type,
        key: {"elements": [{"text_run": {"content": text[:1800]}}]},
    }


def append_blocks(token: str, doc_id: str, blocks: list) -> None:
    for i in range(0, len(blocks), 40):
        resp = api(
            "POST",
            f"/docx/v1/documents/{doc_id}/blocks/{doc_id}/children",
            {"children": blocks[i:i + 40], "index": -1},
            token,
        )
        if resp.get("code") != 0:
            print("append failed:", resp.get("code"), resp.get("msg"))
            sys.exit(2 if resp.get("code") == SCOPE_DENIED else 1)


def chat_doc(token: str, state: dict, chat_id: str, chat_type: str) -> str:
    docs = state.setdefault("chat_docs", {})
    if chat_id in docs:
        return docs[chat_id]
    space_id = json.loads(WIKI.read_text())["space_id"]
    kind = "单聊" if chat_type == "p2p" else "群聊"
    resp = api(
        "POST",
        f"/wiki/v2/spaces/{space_id}/nodes",
        {"obj_type": "docx", "node_type": "origin",
         "title": f"沟通记录-{kind}-{chat_id[-6:]}（muse001）"},
        token,
    )
    if resp.get("code") != 0:
        print("create chat doc failed:", resp.get("code"), resp.get("msg"))
        sys.exit(2 if resp.get("code") == SCOPE_DENIED else 1)
    docs[chat_id] = resp["data"]["node"]["obj_token"]
    STATE.write_text(json.dumps(state, ensure_ascii=False, indent=2))
    print("chat doc created:", chat_id[-6:], docs[chat_id])
    return docs[chat_id]


def main() -> None:
    token = tenant_token()
    state = json.loads(STATE.read_text()) if STATE.exists() else {}
    now = datetime.now()

    shared = (BASE / "SHARED_MEMORY.md").read_text()
    digest = hashlib.sha256(shared.encode()).hexdigest()
    if state.get("doc_id") and digest != state.get("shared_hash"):
        append_blocks(token, state["doc_id"], [
            text_block(f"{now:%Y-%m-%d %H:%M} 共享记忆更新（muse001）", 4),
            text_block(shared),
        ])
        state["shared_hash"] = digest
        print("shared memory snapshot synced")

    archive = BASE / "archive.jsonl"
    lines = archive.read_text().splitlines() if archive.exists() else []
    new = lines[state.get("synced_lines", 0):]
    by_chat: dict[str, list] = {}
    for raw in new:
        try:
            r = json.loads(raw)
        except json.JSONDecodeError:
            continue
        by_chat.setdefault(r.get("chat_id", "unknown"), []).append(r)
    for chat_id, records in by_chat.items():
        doc_id = chat_doc(token, state, chat_id, records[0].get("chat_type", "p2p"))
        blocks = [text_block(f"{now:%Y-%m-%d %H:%M} 同步（新增 {len(records)} 条）", 5)]
        for r in records:
            ts = datetime.fromtimestamp(r.get("received_at", 0)).strftime("%m-%d %H:%M")
            blocks.append(text_block(f"[{ts}] {r.get('role', 'Thomas')}：{r.get('text', '')}"))
        append_blocks(token, doc_id, blocks)

    state["synced_lines"] = len(lines)
    state["last_sync"] = now.strftime("%Y-%m-%d %H:%M")
    STATE.write_text(json.dumps(state, ensure_ascii=False, indent=2))
    print(f"synced {len(new)} records across {len(by_chat)} chats")


if __name__ == "__main__":
    main()
