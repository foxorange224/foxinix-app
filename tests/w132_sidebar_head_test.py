#!/usr/bin/env python3
"""W132: en escritorio los botones ＋/contraer del sidebar quedan a la
derecha, no pegados al logo. El perfil móvil (.mobile-me) está oculto
pero era el primer .icon-btn y se llevaba el margin-left:auto."""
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


JS = r"""(async () => {
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const boot = async () => {
    let t = Date.now();
    while (Date.now() - t < 12000 && window.__fm && __fm.store.booting) {
      await sleep(120);
    }
  };
  await boot();
  if (window.__fm && __fm.store) {
    __fm.store.showPeople = false;
    __fm.store.showArchived = false;
  }
  await sleep(700);
  const h = document.querySelector('.side-head');
  const sb = document.querySelector('.sidebar');
  const plus = h ? h.querySelector('.side-new') : null;
  const fold = h ? h.querySelector('.side-fold') : null;
  const logo = h ? h.querySelector('.side-logo-word') : null;
  if (!h || !sb || !plus || !fold || !logo) {
    return JSON.stringify({fail: 'sin header/logo/botones'});
  }
  const rect = el => {
    const r = el.getBoundingClientRect();
    return {x: r.x, y: r.y, w: r.width, h: r.height,
            right: r.right, bottom: r.bottom};
  };
  const hr = h.getBoundingClientRect();
  const sr = sb.getBoundingClientRect();
  const pr = plus.getBoundingClientRect();
  const fr = fold.getBoundingClientRect();
  const lr = logo.getBoundingClientRect();
  const visibleBtns = Array.from(h.querySelectorAll('.icon-btn'))
    .filter(el => getComputedStyle(el).display !== 'none')
    .map(el => el.className);
  return JSON.stringify({
    sidebar: rect(sb),
    head: rect(h),
    logo: rect(logo),
    plus: rect(plus),
    fold: rect(fold),
    plusGapLogo: pr.left - lr.right,
    plusGapFold: fr.left - pr.right,
    foldGapRight: sr.right - fr.right,
    headEqualsSidebar: Math.abs(hr.width - sr.width) <= 1,
    plusMl: getComputedStyle(plus).marginLeft,
    foldMl: getComputedStyle(fold).marginLeft,
    visibleBtns: visibleBtns,
    plusBeforeFold: pr.left < fr.left,
    foldAfterPlus: fr.left >= pr.right - 1,
    buttonsInside: pr.left >= sr.left && fr.right <= sr.right + 1,
  });
})()"""


def shot(url, out, js=None, width=None, height=None, timeout=150):
    cmd = [str(ct.PY), str(ct.SHOT), url, str(out), "--wait", "900"]
    if width and height:
        cmd += ["--width", str(width), "--height", str(height), "--viewport"]
    if js:
        cmd += ["--js", js]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    res = None
    for line in r.stdout.splitlines():
        if line.startswith("JSRES: "):
            raw = line[7:].strip()
            try:
                v = json.loads(raw)
                res = v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)
            except Exception:
                res = raw.strip('"')
    ok = r.returncode == 0 and "SHOT:" in r.stdout
    return ok, res, (r.stdout + r.stderr)


def main():
    global BASE
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default=BASE)
    BASE = ap.parse_args().base
    tag = uuid.uuid4().hex[:6]
    A = ct.register(BASE, f"w132a{tag}@t.fi", f"w132a{tag}")
    print(f"· A={A['user']['username']}")

    ok, res, log = shot(BASE + "/app", SHOTS / "w132-0-sesion.png",
                        js=sess_js(A), width=1366, height=768)
    print("· sesión:", res or "(sin jsres)", "ok=", ok)

    results = {}
    for label, w, h in (("ancho", 1366, 768), ("estrecho", 800, 600)):
        ok, res, log = shot(BASE + "/app", SHOTS / f"w132-{label}.png",
                            js=JS, width=w, height=h, timeout=180)
        print(f"· {label} ({w}x{h}) ok=", ok, "res=", res)
        if not res:
            print(log[-1500:])
            continue
        try:
            results[label] = json.loads(res)
        except json.JSONDecodeError:
            results[label] = json.loads(json.loads('"' + res + '"'))

    checks = {}
    for label, r in results.items():
        if r.get("fail"):
            checks[f"{label}: sin header"] = False
            continue
        checks[f"{label}: header ocupa el sidebar"] = r.get("headEqualsSidebar") is True
        checks[f"{label}: ＋ a la derecha del logo (hueco >20px)"] = r.get("plusGapLogo", 0) > 20
        checks[f"{label}: contraer a la derecha del ＋"] = r.get("foldAfterPlus") is True
        checks[f"{label}: contraer pegado al borde derecho (<20px)"] = 0 <= r.get("foldGapRight", 999) < 20
        checks[f"{label}: botones dentro del sidebar"] = r.get("buttonsInside") is True
    for name, good in checks.items():
        print(("  ✓ " if good else "  ✗ ") + name)
    print(f"\n{sum(checks.values())} PASS / {len(checks) - sum(checks.values())} FAIL")


if __name__ == "__main__":
    main()
