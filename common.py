"""Shared helpers for the Feishu bridge: credentials, token, API calls.

Credentials live in .env next to this file (chmod 600), never in code.
All Feishu API traffic goes through the VM proxy when one is configured.
"""
import json
import os
import urllib.error
import urllib.request
from pathlib import Path

BASE = Path(__file__).resolve().parent
API = "https://open.feishu.cn/open-apis"


def load_env() -> None:
    env_file = BASE / ".env"
    if env_file.exists():
        for line in env_file.read_text().splitlines():
            if "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


def api(method: str, path: str, payload: dict | None = None, token: str = "") -> dict:
    req = urllib.request.Request(
        API + path,
        data=json.dumps(payload).encode() if payload is not None else None,
        headers={
            "Content-Type": "application/json",
            **({"Authorization": f"Bearer {token}"} if token else {}),
        },
        method=method,
    )
    proxy = os.environ.get("https_proxy") or os.environ.get("HTTPS_PROXY")
    opener = urllib.request.build_opener(
        urllib.request.ProxyHandler({"https": proxy, "http": proxy} if proxy else {})
    )
    import time

    for attempt in range(3):
        try:
            with opener.open(req, timeout=30) as resp:
                return json.loads(resp.read())
        except urllib.error.HTTPError as e:
            try:
                return json.loads(e.read() or b"{}")
            except json.JSONDecodeError:
                if attempt == 2:
                    raise
                time.sleep(2 * (attempt + 1))
        except (urllib.error.URLError, ConnectionError, TimeoutError):
            if attempt == 2:
                raise
            time.sleep(2 * (attempt + 1))


def tenant_token() -> str:
    load_env()
    auth = api(
        "POST",
        "/auth/v3/tenant_access_token/internal",
        {"app_id": os.environ["FEISHU_APP_ID"], "app_secret": os.environ["FEISHU_APP_SECRET"]},
    )
    if auth.get("code") != 0:
        raise RuntimeError(f"token failed: {auth.get('code')} {auth.get('msg')}")
    return auth["tenant_access_token"]
