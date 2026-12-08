#!/usr/bin/env python3
"""W131: verificación real del reproductor de video (play centrado,
volumen VERTICAL arriba del altavoz, hitbox continuo, mute real, hora
visible). W133 añade la comprobación del trayecto altavoz → slider."""
import argparse
import json
import subprocess
import sys
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
import chat_ui_test as ct  # noqa: E402

SHOTS = Path("/tmp/opencode")
BASE = "http://127.0.0.1:8899"


def sess_js(u):
    sess = json.dumps({"access": u["access"], "refresh": u["refresh"],
                       "user": u["user"], "pendingEmail": ""})
    return ct.JS_INJECT.replace(
        "SESSION_JSON", sess.replace("\\", "\\\\").replace("'", "\\'"))


def make_video(path):
    r = subprocess.run(
        ["ffmpeg", "-y", "-f", "lavfi", "-i", "color=c=0x2b6cb0:s=320x180:d=3",
         "-pix_fmt", "yuv420p", str(path)],
        capture_output=True, text=True, timeout=60)
    if r.returncode != 0:
        raise SystemExit("ffmpeg falló: " + r.stderr[-800:])
    return path


JS = r"""(async () => {
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const wait = async (sel, ms = 12000) => {
    const t = Date.now();
    while (Date.now() - t < ms) {
      const el = document.querySelector(sel);
      if (el) return el;
      await sleep(80);
    }
    return null;
  };
  const boot = async () => {
    let tb = Date.now();
    while (Date.now() - tb < 12000 && __fm.store.booting) await sleep(120);
  };
  const findChat = (txt) => Array.from(document.querySelectorAll('.chat-item'))
    .find(function (el) { return el.textContent.indexOf(txt) >= 0; });
  await boot();
  const item = findChat('«BU»');
  if (!item) return JSON.stringify({fail: 'no encontré el chat'});
  item.click();
  const vd = await wait('.msg[data-mid="«MID»"] .b-video', 15000);
  if (!vd) return JSON.stringify({fail: 'no encontré el video'});
  vd.scrollIntoView({block: 'center'});
  const v = vd.querySelector('video');
  const t0 = Date.now();
  while (Date.now() - t0 < 15000) {
    if (v.readyState >= 1 && v.videoHeight) break;
    await sleep(150);
  }
  vd.dispatchEvent(new MouseEvent('mousemove', {bubbles: true}));
  await sleep(300);

  const out = {ready: v.readyState, vh: v.videoHeight, vw: v.videoWidth,
               dur: v.duration};
  const pb = vd.querySelector('.v-center');
  out.playBtn = !!pb;
  if (pb) {
    const br = pb.getBoundingClientRect();
    const path = pb.querySelector('path');
    const pr = path ? path.getBoundingClientRect() : null;
    out.playBtnRect = {x: br.x, y: br.y, w: br.width, h: br.height};
    if (pr) {
      out.playIconRect = {x: pr.x, y: pr.y, w: pr.width, h: pr.height};
      out.playIconDX = (pr.x + pr.width / 2) - (br.x + br.width / 2);
      out.playIconDY = (pr.y + pr.height / 2) - (br.y + br.height / 2);
    }
    out.playPath = path ? path.getAttribute('d') : '';
  }
  const bar = vd.querySelector('.v-bar');
  const vdRect = vd.getBoundingClientRect();
  out.bar = !!bar;
  out.time = !!vd.querySelector('.v-time');
  out.timeText = (vd.querySelector('.v-time') || {}).textContent || '';

  const wrap = vd.querySelector('.v-vol-wrap');
  const volBtn = vd.querySelector('.v-vol-btn');
  const fsBtn = vd.querySelector('.v-fs');
  out.volBtn = !!volBtn;
  out.fsBtn = !!fsBtn;
  out.fsFirst = !!(bar && fsBtn && bar.firstElementChild === fsBtn);
  if (wrap && volBtn && bar) {
    wrap.dispatchEvent(new MouseEvent('mouseenter', {bubbles: false}));
    await sleep(250);
    const vp = vd.querySelector('.v-vol');
    out.volOpen = !!vp;
    if (vp) {
      const cs = getComputedStyle(vp);
      const vr = vp.getBoundingClientRect();
      const br2 = volBtn.getBoundingClientRect();
      out.volOpacity = cs.opacity;
      out.volDisplay = cs.display;
      out.volPointer = cs.pointerEvents;
      out.volRect = {x: vr.x, y: vr.y, w: vr.width, h: vr.height};
      out.volBtnRect = {x: br2.x, y: br2.y, w: br2.width, h: br2.height};
      out.volAboveBtn = vr.bottom <= br2.top + 2.5;
      out.volNoGap = vr.bottom >= br2.top - 1;
      out.volCenteredX = Math.abs((vr.x + vr.width / 2) -
                                  (br2.x + br2.width / 2)) <= 1.5;
      out.volInsideVideo = vr.top >= vdRect.top - 1 &&
                           vr.bottom <= vdRect.bottom + 1;
      /* W133: el trayecto altavoz → slider no puede tener ningún
         elemento ajeno al wrap encima (la hora interior .v-meta lo
         capturaba y disparaba mouseleave al subir). */
      const hitX = br2.x + br2.width / 2;
      let hitGap = null;
      for (let yy = Math.ceil(br2.top); yy >= Math.floor(vr.top); yy -= 2) {
        const el = document.elementFromPoint(hitX, yy);
        if (!el || !wrap.contains(el)) {
          hitGap = {y: yy, el: el ? (el.className || el.tagName) : null};
          break;
        }
      }
      out.hitboxContinuo = !hitGap;
      out.hitboxGap = hitGap;
      const sl = vp.querySelector('.v-slider');
      out.slider = !!sl;
      if (sl) {
        const sr = sl.getBoundingClientRect();
        out.sliderRect = {x: sr.x, y: sr.y, w: sr.width, h: sr.height};
        out.sliderVertical = sr.height >= 40 && sr.width <= 24;
        sl.value = '0.4';
        sl.dispatchEvent(new Event('input', {bubbles: true}));
        await sleep(300);
        out.volumeAfterSlider = v.volume;
        out.mutedAfterSlider = v.muted;
      }
    }
    volBtn.click();
    await sleep(250);
    out.mutedAfterClick = v.muted;
    const u1 = volBtn.querySelector('use');
    out.iconAfterMute = u1 ? u1.getAttribute('href') : '';
    volBtn.click();
    await sleep(250);
    out.mutedAfterSecondClick = v.muted;
    out.volumeAfterUnmute = v.volume;
    const u2 = volBtn.querySelector('use');
    out.iconAfterUnmute = u2 ? u2.getAttribute('href') : '';
    wrap.dispatchEvent(new MouseEvent('mouseleave', {bubbles: false}));
    await sleep(250);
    out.volClosed = !vd.querySelector('.v-vol');
    /* reabrir para que la captura muestre el slider */
    wrap.dispatchEvent(new MouseEvent('mouseenter', {bubbles: false}));
    await sleep(250);
  }
  return JSON.stringify(out);
})()"""


def main():
    global BASE
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default=BASE)
    BASE = ap.parse_args().base
    tag = uuid.uuid4().hex[:6]
    A = ct.register(BASE, f"w131a{tag}@t.fi", f"w131a{tag}")
    B = ct.register(BASE, f"w131b{tag}@t.fi", f"w131b{tag}")
    st, r = ct.dm_between(BASE, A["access"], B["access"],
                          A["user"]["username"], B["user"]["username"])
    assert st in (200, 201), (st, r)
    dm = r["chat"]["id"]
    video = make_video(SHOTS / f"w131-{tag}.mp4")
    up = ct.upload(BASE, B["access"], video)
    msg = ct.send(BASE, B["access"], dm,
                  {"kind": "file", "body": "", "media_id": up["id"],
                   "client_msg_id": str(uuid.uuid4())})
    print(f"· A={A['user']['username']} B={B['user']['username']} "
          f"dm={dm} mid={msg['id']}")

    # inyectar sesión de A
    ok, res, ev, log = ct.run_shot(BASE + "/app",
                                   SHOTS / "w131-0-sesion.png",
                                   js=sess_js(A), wait=800)
    print("· sesión:", res or "(sin jsres)", "ok=", ok)
    if not ok:
        print(log[-1500:])

    js = JS.replace("«BU»", B["user"]["username"]).replace("«MID»", str(msg["id"]))
    ok, res, ev, log = ct.run_shot(BASE + "/app",
                                   SHOTS / "w131-1-player.png",
                                   js=js, wait=800, timeout=180)
    print("· player ok=", ok)
    print("JSRES:", res)
    if not res:
        print(log[-2500:])
        return
    try:
        out = json.loads(res)
    except json.JSONDecodeError:
        out = json.loads(json.loads('"' + res + '"'))
    dx = out.get("playIconDX")
    dy = out.get("playIconDY")
    dx = 99 if dx is None else abs(dx)
    dy = 99 if dy is None else abs(dy)
    checks = {
        "video cargado": out.get("ready", 0) >= 1 and out.get("vh", 0) > 0,
        "botón de play visible": out.get("playBtn") is True,
        "icono de play centrado (|dx|<=1.5)": dx <= 1.5,
        "icono de play centrado (|dy|<=1.5)": dy <= 1.5,
        "hora visible": out.get("time") is True and " / " in (out.get("timeText") or ""),
        "hover abre el slider": out.get("volOpen") is True,
        "slider visible (opacity 1)": out.get("volOpacity") == "1",
        "slider clicable": out.get("volPointer") != "none",
        "slider VERTICAL (alto>=40, ancho<=24)": out.get("sliderVertical") is True,
        "slider ARRIBA del altavoz": out.get("volAboveBtn") is True,
        "slider toca el altavoz (sin hueco de hover)": out.get("volNoGap") is True,
        "slider centrado sobre el altavoz": out.get("volCenteredX") is True,
        "slider dentro del video (sin recorte)": out.get("volInsideVideo") is True,
        "hitbox continuo del altavoz al slider": out.get("hitboxContinuo") is True,
        "pantalla completa sigue al inicio de la barra": out.get("fsFirst") is True,
        "slider mueve volume (~0.4)": abs((out.get("volumeAfterSlider") or 0) - 0.4) < 0.03,
        "clic silencia": out.get("mutedAfterClick") is True,
        "icono cambia a mute": out.get("iconAfterMute") == "#i-mute",
        "segundo clic devuelve sonido": out.get("mutedAfterSecondClick") is False,
        "volumen restaurado": abs((out.get("volumeAfterUnmute") or 0) - 0.4) < 0.03,
        "icono vuelve a volumen": out.get("iconAfterUnmute") == "#i-vol",
        "mouseleave cierra el slider": out.get("volClosed") is True,
    }
    for name, good in checks.items():
        print(("  ✓ " if good else "  ✗ ") + name)
    print(f"\n{sum(checks.values())} PASS / {len(checks) - sum(checks.values())} FAIL")
    print("captura:", SHOTS / "w131-1-player.png")


if __name__ == "__main__":
    main()
