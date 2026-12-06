#!/usr/bin/env python3
"""W118: el redirect de /chat no debe atrapar otros prefijos.

Comprueba contra un servidor de landing real (8844 por defecto):
  - /chat, /chat/ y /chat/... -> 301 a /app...
  - la subruta y la query se conservan
  - /chatter, /chats, /chatmost, /chat-xyz -> 404 (no /appter, /apps…)
  - /app y sus subrutas siguen sirviendo el shell (200)

Uso:
  server/.venv/bin/python tests/w118_landing_redirect_test.py
  server/.venv/bin/python tests/w118_landing_redirect_test.py \
      --base https://foxinix.qzz.io
"""
from __future__ import annotations

import argparse
import http.client
import sys
from urllib.parse import urlsplit

ap = argparse.ArgumentParser()
ap.add_argument("--base", default="http://127.0.0.1:8844")
BASE = ap.parse_args().base.rstrip("/")

ok = 0
fail = 0


def chk(name: str, cond: bool, extra: str = "") -> None:
    global ok, fail
    if cond:
        ok += 1
        print(f"  ok   {name}")
    else:
        fail += 1
        print(f"  FAIL {name}  {extra}")


def get(path: str) -> tuple[int, str | None, bytes, str]:
    u = urlsplit(BASE)
    if u.scheme == "https":
        conn = http.client.HTTPSConnection(u.hostname, u.port or 443, timeout=15)
    else:
        conn = http.client.HTTPConnection(u.hostname, u.port or 80, timeout=15)
    try:
        conn.request("GET", path, headers={"Host": u.netloc})
        res = conn.getresponse()
        body = res.read(512)
        return res.status, res.getheader("Location"), body, res.getheader("Content-Type") or ""
    finally:
        conn.close()


def check_redirect(path: str, location: str) -> None:
    status, loc, _, _ = get(path)
    chk(f"{path} -> 301 {location}", status == 301 and loc == location,
        f"status={status} location={loc!r}")


def check_not_redirect(path: str) -> None:
    status, loc, _, ctype = get(path)
    chk(f"{path} no redirige a /app*", status != 301 and loc is None,
        f"status={status} location={loc!r}")
    chk(f"{path} -> 404", status == 404 and "text/html" in ctype,
        f"status={status} content-type={ctype!r}")


def check_shell(path: str) -> None:
    status, loc, _, ctype = get(path)
    chk(f"{path} -> 200 shell", status == 200 and "text/html" in ctype and loc is None,
        f"status={status} location={loc!r} content-type={ctype!r}")


print(f"W118 landing redirect ({BASE})")
check_redirect("/chat", "/app")
check_redirect("/chat/", "/app")
check_redirect("/chat/user/1", "/app/user/1")
check_redirect("/chat/user/1?m=5", "/app/user/1?m=5")
check_redirect("/chat/group/123?m=9&x=1", "/app/group/123?m=9&x=1")
for path in ("/chatter", "/chats", "/chatmost", "/chat-xyz"):
    check_not_redirect(path)
check_shell("/")
check_shell("/app")
check_shell("/app/user/1")
check_shell("/app/group/135150274588")

print(f"\n{ok} PASS / {fail} FAIL")
sys.exit(1 if fail else 0)
