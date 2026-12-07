#!/usr/bin/env python3
"""W127: borrar un mensaje no debe romper la biblioteca de stickers/GIFs.

Regresión: `delete_message` solo consultaba mensajes, avatares y favoritos
de GIFs, así que el archivo que originó un sticker se borraba de disco y la
biblioteca personal (`user_assets`) quedaba con una URL muerta.

También comprueba que el borrado normal sigue limpiando el adjunto cuando
ya nadie lo referencia.

Uso: server/.venv/bin/python tests/w127_asset_delete_test.py [--base http://127.0.0.1:8899]
"""
import argparse
import json
import sys
import urllib.error
import urllib.request
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
import chat_ui_test as ct  # noqa: E402
from PIL import Image  # noqa: E402

SHOTS = Path("/tmp/opencode")
_pass = [0]
_fail = [0]


def step(name, cond, detail=""):
    if cond:
        _pass[0] += 1
        print(f"  ✓ {name}")
    else:
        _fail[0] += 1
        print(f"  ✗ {name}: {detail}")


def status(url):
    """GET sin parsear el cuerpo (las URLs de media devuelven binario)."""
    try:
        with urllib.request.urlopen(url, timeout=20) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:8899")
    a = ap.parse_args()
    SHOTS.mkdir(parents=True, exist_ok=True)
    tag = uuid.uuid4().hex[:6]

    print("→ usuarios, amistad y DM")
    A = ct.register(a.base, f"w127a{tag}@t.fi", f"w127a{tag}")
    B = ct.register(a.base, f"w127b{tag}@t.fi", f"w127b{tag}")
    st, dm = ct.dm_between(
        a.base, A["access"], B["access"],
        A["user"]["username"], B["user"]["username"],
    )
    cid = (dm.get("chat") or {}).get("id")
    step("DM creada", st in (200, 201) and bool(cid), dm)

    image = SHOTS / f"w127-{tag}.png"
    Image.new("RGB", (64, 64), (255, 120, 0)).save(image)
    media = ct.upload(a.base, A["access"], image)

    st, saved = ct.http(
        "POST", a.base + "/api/assets",
        {"kind": "sticker", "media_id": media["id"]}, token=A["access"],
    )
    asset = (saved.get("asset") or {}) if st == 201 else {}
    step("sticker guardado en la biblioteca",
         st == 201 and asset.get("media_id") == media["id"], (st, saved))

    msg = ct.send(a.base, A["access"], cid, {
        "kind": "sticker", "body": "", "media_id": media["id"],
    })
    step("sticker enviado al chat", (msg.get("media") or {}).get("id") == media["id"],
         msg)

    st, res = ct.http(
        "DELETE", a.base + f"/api/chats/{cid}/messages/{msg['id']}",
        token=A["access"],
    )
    step("mensaje eliminado", st == 200 and res.get("ok") is True, (st, res))

    st, lib = ct.http("GET", a.base + "/api/assets", token=A["access"])
    stickers = lib.get("stickers") or []
    kept = [s for s in stickers if s.get("media_id") == media["id"]]
    step("la biblioteca conserva el sticker", st == 200 and bool(kept), lib)
    if kept:
        code = status(a.base + kept[0]["url"])
        step("la URL del sticker sigue viva", code == 200, code)

    if kept:
        st, res = ct.http(
            "DELETE", a.base + f"/api/assets/{kept[0]['id']}", token=A["access"]
        )
        step("se puede quitar el sticker de la biblioteca",
             st == 200 and res.get("ok") is True, (st, res))
        code = status(a.base + kept[0]["url"])
        step("sin biblioteca ni mensajes la URL caduca", code == 404, code)

    # Control: un adjunto normal (sin otros usos) se sigue borrando al
    # eliminar el mensaje.
    other = ct.upload(a.base, A["access"], image)
    msg2 = ct.send(a.base, A["access"], cid, {
        "kind": "image", "body": "", "media_id": other["id"],
    })
    before = status(a.base + other["url"])
    st, res = ct.http(
        "DELETE", a.base + f"/api/chats/{cid}/messages/{msg2['id']}",
        token=A["access"],
    )
    after = status(a.base + other["url"])
    step("adjunto sin otros usos: vivo antes y borrado tras el mensaje",
         before == 200 and st == 200 and after == 404,
         (before, st, after, res))

    print(f"\n{_pass[0]} PASS / {_fail[0]} FAIL")
    raise SystemExit(1 if _fail[0] else 0)


if __name__ == "__main__":
    main()
