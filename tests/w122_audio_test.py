#!/usr/bin/env python
"""W122: notas de voz sin depender de un flag persistente de Ogg roto.

El fallo reportado en Mypal: una sesión anterior marcó Ogg/Vorbis como
roto y la cadena pedía WAV directamente; ese navegador no trae
decodificador WAV (media.wave.enabled=false) y la nota quedaba muda.
La cadena nueva es Ogg → WAV → MP3 y prueba Ogg aunque canPlayType
devuelva ''.

  1. Ogg marcado como roto + WAV deshabilitado → reproduce Ogg (antes
     pedía WAV y fallaba).
  2. Ogg deshabilitado → cae a WAV PCM y reproduce.
  3. Ogg y WAV deshabilitados → cae a MP3 y reproduce.

Uso: server/.venv/bin/python tests/w122_audio_test.py [--base http://127.0.0.1:8899]
"""
import argparse
import json
import shutil
import subprocess
import sys
import urllib.request
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tests"))

import chat_ui_test as ct  # noqa: E402

SHOTS = Path("/tmp/opencode")
PROFILE = Path("/tmp/opencode/ffprof")

_pass = [0]
_fail = [0]


def step(name, cond, detail=""):
    if cond:
        _pass[0] += 1
        print(f"  \u2713 {name}")
    else:
        _fail[0] += 1
        print(f"  \u2717 {name}: {detail}")


def shot(url, out, js=None, prefs=None, wait=400, timeout=240):
    cmd = [str(ct.PY), str(ct.SHOT), url, str(out), "--wait", str(wait)]
    if js:
        cmd += ["--js", js]
    for p in prefs or []:
        cmd += ["--pref", p]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    res = None
    for line in r.stdout.splitlines():
        if line.startswith("JSRES: "):
            try:
                v = json.loads(line[7:].strip())
                res = v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)
            except Exception:
                res = line[7:].strip()
    ok = r.returncode == 0 and "SHOT:" in r.stdout
    return ok, res, (r.stdout + r.stderr)


def sess_js(u):
    sess = json.dumps({"access": u["access"], "refresh": u["refresh"],
                       "user": u["user"], "pendingEmail": ""})
    return ct.JS_INJECT.replace(
        "SESSION_JSON", sess.replace("\\", "\\\\").replace("'", "\\'"))


OPEN_CHAT_JS = """(async () => {
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const wait = async (sel, ms) => {
    const t = Date.now();
    while (Date.now() - t < ms) {
      const el = document.querySelector(sel);
      if (el) return el;
      await sleep(100);
    }
    return null;
  };
  localStorage.setItem('fm.mc.audio/mpeg', '1');
  localStorage.setItem('fm.mc.audio/ogg-vorbis', '1');
  const item = await wait('.chat-list .chat-item', 15000);
  if (!item) return JSON.stringify({fail: 'sin lista'});
  item.click();
  const au = await wait('.b-afile audio', 15000);
  if (!au) return JSON.stringify({fail: 'sin audio'});
  const t0 = Date.now();
  while (Date.now() - t0 < 20000 && !(au.duration > 0) && !au.error) {
    await sleep(150);
  }
  let type = '';
  try {
    const r = await fetch(au.currentSrc || au.src);
    const b = await r.blob();
    type = b.type;
  } catch (e) {}
  return JSON.stringify({
    type: type,
    dur: au.duration,
    err: au.error ? au.error.code : 0,
    toast: Array.from(document.querySelectorAll('.toast, .fm-toast'))
      .map(el => el.textContent.trim()).filter(Boolean).join(' | '),
  });
})()"""


def run_case(name, prefs, expect_type, expect_toast=False):
    shutil.rmtree(PROFILE, ignore_errors=True)
    ok, res, log = shot(BASE + "/app", SHOTS / f"w122-{name}-sess.png",
                        js=sess_js(A))
    step(f"{name}: sesión inyectada", ok and res == "sesión inyectada", log[-300:])
    ok, res, log = shot(BASE + "/app", SHOTS / f"w122-{name}.png",
                        js=OPEN_CHAT_JS, prefs=prefs, wait=800)
    try:
        d = json.loads(res) if res else {}
    except Exception:
        d = {}
    if expect_toast:
        cond = ok and d.get("err") and "No se pudo reproducir" in (d.get("toast") or "")
    else:
        cond = (ok and d.get("type") == expect_type and
                d.get("dur", 0) > 0 and d.get("err") == 0)
    step(f"{name}: {expect_type or 'error claro'}", cond, f"{res} {log[-400:]}")


def main():
    global BASE, A
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:8899")
    a = ap.parse_args()
    BASE = a.base
    SHOTS.mkdir(parents=True, exist_ok=True)
    shutil.rmtree(PROFILE, ignore_errors=True)

    tag = uuid.uuid4().hex[:6]
    A = ct.register(BASE, f"w122a{tag}@t.fi", f"w122a{tag}")
    B = ct.register(BASE, f"w122b{tag}@t.fi", f"w122b{tag}")
    st, g = ct.dm_between(BASE, A["access"], B["access"],
                          A["user"]["username"], B["user"]["username"])
    if st not in (200, 201):
        raise SystemExit(f"✗ crear dm: {st} {g}")
    dm = g["chat"]["id"]

    mp3 = SHOTS / "w122-voz.mp3"
    r = subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-f", "lavfi",
         "-i", "sine=frequency=440:duration=1.2",
         "-c:a", "libmp3lame", "-q:a", "5", str(mp3)],
        capture_output=True, text=True, timeout=60,
    )
    if r.returncode != 0 or not mp3.is_file():
        raise SystemExit("✗ ffmpeg no pudo generar el MP3 de prueba")
    up = ct.upload(BASE, A["access"], mp3)
    # Generar los tres derivados antes de la UI: la prueba mide la cadena
    # del navegador, no el tiempo de ffmpeg del servidor.
    for fmt in ("ogg", "wav", "mp3"):
        with urllib.request.urlopen(BASE + up["url"] + "&fmt=" + fmt,
                                    timeout=60) as r:
            if r.status != 200:
                raise SystemExit(f"✗ ?fmt={fmt}: {r.status}")
    ct.send(BASE, A["access"], dm,
            {"kind": "file", "body": "", "media_id": up["id"],
             "client_msg_id": str(uuid.uuid4())})

    print("→ 1/3 el flag viejo de Ogg no fuerza WAV")
    run_case("ogg-con-flag", ["media.wave.enabled=false"], "audio/ogg")

    print("→ 2/3 Ogg no disponible → WAV")
    run_case("wav", ["media.ogg.enabled=false"], "audio/wav")

    print("→ 3/3 Ogg y WAV no disponibles → MP3")
    run_case("mp3", ["media.ogg.enabled=false", "media.wave.enabled=false"],
             "audio/mpeg")

    shutil.rmtree(PROFILE, ignore_errors=True)
    ct.cleanup_db()

    print(f"\nW122: {_pass[0]} bien, {_fail[0]} mal")
    sys.exit(1 if _fail[0] else 0)


if __name__ == "__main__":
    main()
