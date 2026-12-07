#!/usr/bin/env python3
"""W128: la limpieza no debe borrar archivos de la biblioteca personal.

Regresión: `prune_orphan_media` no miraba `user_assets`; un sticker/GIF
guardado en la biblioteca y sin mensaje que lo referenciara se borraba de
disco al pasar la limpieza de un día.

Uso: server/.venv/bin/python tests/w128_cleanup_assets_test.py
"""
import os
import sys
import time
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "server"))
from app import cleanup, config, db, security  # noqa: E402

_pass = [0]
_fail = [0]


def step(name, cond, detail=""):
    if cond:
        _pass[0] += 1
        print(f"  ✓ {name}")
    else:
        _fail[0] += 1
        print(f"  ✗ {name}: {detail}")


def main():
    db.init_db()
    tag = uuid.uuid4().hex[:8]
    now = int(time.time())
    old = now - 6 * 86400
    rel_keep = f"w128/{tag}-keep.png"
    rel_orphan = f"w128/{tag}-orphan.png"
    path_keep = config.MEDIA_DIR / rel_keep
    path_orphan = config.MEDIA_DIR / rel_orphan
    path_keep.parent.mkdir(parents=True, exist_ok=True)
    path_keep.write_bytes(b"\x89PNG\r\n\x1a\nkeep")
    path_orphan.write_bytes(b"\x89PNG\r\n\x1a\norphan")

    user_id = media_keep = media_orphan = None
    try:
        with db.tx() as conn:
            cur = conn.execute(
                "INSERT INTO users (email, username, password_hash, created_at)"
                " VALUES (?, ?, ?, ?)",
                (f"w128{tag}@t.fi", f"w128{tag}",
                 security.hash_password("Foxpass123!"), now),
            )
            user_id = int(cur.lastrowid)
            rows = []
            for rel, name in ((rel_keep, "keep.png"), (rel_orphan, "orphan.png")):
                cur = conn.execute(
                    "INSERT INTO media (owner_id, path, mime, size, name, slug,"
                    " created_at) VALUES (?, ?, 'image/png', 16, ?, ?, ?)",
                    (user_id, rel, name, uuid.uuid4().hex, old),
                )
                rows.append(int(cur.lastrowid))
            media_keep, media_orphan = rows
            conn.execute(
                "INSERT INTO user_assets (user_id, kind, media_id, created_at)"
                " VALUES (?, 'sticker', ?, ?)",
                (user_id, media_keep, old),
            )

        removed = cleanup.prune_orphan_media(older_than=3600)

        kept = db.one("SELECT id FROM media WHERE id = ?", (media_keep,))
        gone = db.one("SELECT id FROM media WHERE id = ?", (media_orphan,))
        step("el medio de la biblioteca sobrevive a la limpieza",
             kept is not None, kept)
        step("el archivo de la biblioteca sigue en disco", path_keep.is_file())
        step("un huérfano real sí se limpia", gone is None, gone)
        step("el archivo huérfano se borra del disco", not path_orphan.is_file())
        step("la limpieza devuelve al menos el huérfano", removed >= 1, removed)
    finally:
        # Quitar solo lo creado por este test (sin tocar filas ajenas).
        with db.tx() as conn:
            if user_id:
                conn.execute("DELETE FROM user_assets WHERE user_id = ?", (user_id,))
                conn.execute("DELETE FROM media WHERE owner_id = ?", (user_id,))
                conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
        for p in (path_keep, path_orphan):
            try:
                os.unlink(p)
            except OSError:
                pass

    print(f"\n{_pass[0]} PASS / {_fail[0]} FAIL")
    return 1 if _fail[0] else 0


if __name__ == "__main__":
    raise SystemExit(main())
