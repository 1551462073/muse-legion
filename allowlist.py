#!/usr/bin/env python3
"""Fetch the command allowlist from Feishu wiki doc 《指挥权限名单》.

Doc format, one entry per line:
  muse001 | ou_xxxx | Thomas | 指挥
Lines starting with # are comments. Prints JSON list.
Each Muse only trusts entries with its own account name, because
open_id is per-app. Thomas edits the doc to grant/revoke access;
changes take effect on next message, no redeploy.
"""
import json
import sys

from common import BASE, api, tenant_token

STATE = BASE / "sync_state.json"


def fetch() -> list:
    state = json.loads(STATE.read_text())
    doc_id = state["allowlist_doc"]
    token = tenant_token()
    resp = api("GET", f"/docx/v1/documents/{doc_id}/blocks?page_size=500", token=token)
    entries = []
    for block in resp.get("data", {}).get("items", []):
        for key in ("text", "heading2", "heading3"):
            if key in block:
                line = "".join(
                    e.get("text_run", {}).get("content", "")
                    for e in block[key]["elements"]
                ).strip()
                parts = [p.strip() for p in line.split("|")]
                if len(parts) >= 3 and parts[1].startswith("ou_"):
                    entries.append(
                        {"account": parts[0], "open_id": parts[1],
                         "name": parts[2], "role": parts[3] if len(parts) > 3 else ""}
                    )
    return entries


if __name__ == "__main__":
    print(json.dumps(fetch(), ensure_ascii=False, indent=2))
