#!/usr/bin/env python3
"""W119: ventana `around` en GET /chats/{id}/messages.

Test hermético (no toca la DB real): usa FOXMSG_DATA en un directorio
temporal, siembra dos usuarios, un MD y 30 mensajes, y ejerce el endpoint
con TestClient.

Cubre:
  - `around=<id>&limit=N` devuelve una ventana centrada y ascendente.
  - `limit=1` devuelve solo el mensaje pedido.
  - Cerca de los extremos devuelve lo que exista (sin huecos ni error).
  - Un id de OTRO chat o inexistente devuelve lista vacía.
  - `before_seq`/`after_seq` y el modo por defecto siguen intactos.
  - Un usuario ajeno al chat recibe 403.

Uso:
  server/.venv/bin/python tests/w119_around_test.py
"""
from __future__ import annotations

import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

# Configuración ANTES de importar la app: DB temporal y correo en modo log
# (sin SMTP/Resend reales aunque server/.env tenga credenciales).
DATA = Path(tempfile.mkdtemp(prefix="w119-", dir="/tmp/opencode"))
os.environ["FOXMSG_DATA"] = str(DATA)
os.environ["FOXMSG_SECRET"] = "test-secret-w119-0123456789abcdef"
os.environ["FOXMSG_LOG"] = "ERROR"
os.environ["RESEND_API_KEY"] = ""
os.environ["SMTP_HOST"] = ""
os.environ["SMTP_PASSWORD"] = ""

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "server"))

from fastapi.testclient import TestClient  # noqa: E402

from app import db, security  # noqa: E402
from app.main import app  # noqa: E402

passed = 0
failed = 0


def check(name: str, cond: bool, extra: str = "") -> None:
    global passed, failed
    if cond:
        passed += 1
        print(f"  ok   {name}")
    else:
        failed += 1
        print(f"  FAIL {name}  {extra}")


def seqs(resp) -> list[int]:
    return [m["seq"] for m in resp.json().get("messages", [])]


with TestClient(app) as client:
    now = int(time.time())

    def add_user(name: str) -> int:
        return db.execute(
            "INSERT INTO users (email, username, password_hash,"
            " email_verified, created_at) VALUES (?, ?, ?, 1, ?)",
            (f"{name}@w119.test", name, security.hash_password("Test12345!"), now),
        )

    a = add_user("w119a")
    b = add_user("w119b")
    c = add_user("w119c")

    chat = db.execute(
        "INSERT INTO chats (type, dm_key, created_by, created_at)"
        " VALUES ('dm', ?, ?, ?)",
        (f"{a}:{b}", a, now),
    )
    for uid in (a, b):
        db.execute(
            "INSERT INTO chat_members (chat_id, user_id, joined_at)"
            " VALUES (?, ?, ?)",
            (chat, uid, now),
        )
    db.execute(
        "INSERT INTO friend_requests (from_user, to_user, status, created_at,"
        " answered_at) VALUES (?, ?, 'accepted', ?, ?)",
        (a, b, now, now),
    )

    ids: dict[int, int] = {}
    for seq in range(1, 31):
        ids[seq] = db.execute(
            "INSERT INTO messages (chat_id, seq, sender_id, kind, body,"
            " created_at) VALUES (?, ?, ?, 'text', ?, ?)",
            (chat, seq, a if seq % 2 else b, f"mensaje {seq}", now + seq),
        )

    # Otro chat con el usuario C, solo para comprobar el filtro por chat.
    other = db.execute(
        "INSERT INTO chats (type, dm_key, created_by, created_at)"
        " VALUES ('dm', ?, ?, ?)",
        (f"{a}:{c}", a, now),
    )
    for uid in (a, c):
        db.execute(
            "INSERT INTO chat_members (chat_id, user_id, joined_at)"
            " VALUES (?, ?, ?)",
            (other, uid, now),
        )
    alien = db.execute(
        "INSERT INTO messages (chat_id, seq, sender_id, kind, body, created_at)"
        " VALUES (?, 1, ?, 'text', 'ajeno', ?)",
        (other, a, now),
    )

    h = {"Authorization": "Bearer " + security.issue_access(a, True, 0)}
    hc = {"Authorization": "Bearer " + security.issue_access(c, True, 0)}
    url = f"/api/chats/{chat}/messages"

    print("W119 around")

    r = client.get(url, params={"around": ids[10], "limit": 5}, headers=h)
    check("limit 5 centrado en seq 10", r.status_code == 200 and seqs(r) == [8, 9, 10, 11, 12],
          f"status={r.status_code} seqs={seqs(r)}")

    r = client.get(url, params={"around": ids[10], "limit": 1}, headers=h)
    check("limit 1 devuelve solo el objetivo", r.status_code == 200 and seqs(r) == [10],
          f"status={r.status_code} seqs={seqs(r)}")

    r = client.get(url, params={"around": ids[10], "limit": 4}, headers=h)
    check("limit 4 reparte 1 antes / 2 después", r.status_code == 200 and seqs(r) == [9, 10, 11, 12],
          f"status={r.status_code} seqs={seqs(r)}")

    r = client.get(url, params={"around": ids[2], "limit": 5}, headers=h)
    check("cerca del inicio no inventa mensajes", r.status_code == 200 and seqs(r) == [1, 2, 3, 4],
          f"status={r.status_code} seqs={seqs(r)}")

    r = client.get(url, params={"around": ids[30], "limit": 5}, headers=h)
    check("cerca del final no inventa mensajes", r.status_code == 200 and seqs(r) == [28, 29, 30],
          f"status={r.status_code} seqs={seqs(r)}")

    r = client.get(url, params={"around": alien, "limit": 5}, headers=h)
    check("id de otro chat → vacío", r.status_code == 200 and r.json()["messages"] == [],
          f"status={r.status_code} body={r.text[:120]}")

    r = client.get(url, params={"around": 999999999, "limit": 5}, headers=h)
    check("id inexistente → vacío", r.status_code == 200 and r.json()["messages"] == [],
          f"status={r.status_code} body={r.text[:120]}")

    r = client.get(url, headers=h)
    check("sin parámetros sigue devolviendo el final", r.status_code == 200 and len(seqs(r)) == 30
          and seqs(r)[-1] == 30, f"status={r.status_code} seqs={seqs(r)[:3]}…")

    r = client.get(url, params={"before_seq": 11, "limit": 3}, headers=h)
    check("before_seq intacto", r.status_code == 200 and seqs(r) == [8, 9, 10],
          f"status={r.status_code} seqs={seqs(r)}")

    r = client.get(url, params={"after_seq": 28, "limit": 3}, headers=h)
    check("after_seq intacto", r.status_code == 200 and seqs(r) == [29, 30],
          f"status={r.status_code} seqs={seqs(r)}")

    r = client.get(url, params={"around": ids[10], "limit": 5}, headers=hc)
    check("usuario ajeno → 403", r.status_code == 403,
          f"status={r.status_code} body={r.text[:120]}")

print(f"\n{passed} PASS / {failed} FAIL")
shutil.rmtree(DATA, ignore_errors=True)
sys.exit(1 if failed else 0)
