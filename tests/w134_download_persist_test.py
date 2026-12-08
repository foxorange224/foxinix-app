#!/usr/bin/env python3
"""W134: las descargas sobreviven a la recarga y no se repiten.

Comprueba en Firefox real:
  1. Descargar un archivo de texto desde el visor guarda los bytes con la
     MISMA identidad que el menú del mensaje y la descarga automática
     (la ruta /media/..., no la URL de la API ni un blob).
  2. Tras recargar, el mensaje ofrece "Abrir archivo descargado", la
     ficha sigue en la lista y no se hace ninguna petición del archivo.
  3. Una ficha antigua guardada con OTRO origen para la misma ruta
     (como las que dejaba el visor antes de W134 con la URL de la API)
     también se reconoce tras recargar, sin volver a bajarla.
"""
import argparse
import json
import sys
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
import chat_ui_test as ct  # noqa: E402

SHOTS = Path("/tmp/opencode")
BASE = "http://127.0.0.1:8899"
API = "http://localhost:8000"
ALT = "http://127.0.0.1:8000"   # otro origen para simular una ficha vieja


def sess_js(u):
    sess = json.dumps({"access": u["access"], "refresh": u["refresh"],
                       "user": u["user"], "pendingEmail": ""})
    return ct.JS_INJECT.replace(
        "SESSION_JSON", sess.replace("\\", "\\\\").replace("'", "\\'"))


def parse_res(res):
    try:
        return json.loads(res)
    except (TypeError, json.JSONDecodeError):
        return json.loads(json.loads('"' + res + '"'))


def boot(extra):
    return r"""(async () => {
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const wait = async (sel, ms = 15000) => {
    const t = Date.now();
    while (Date.now() - t < ms) {
      const el = document.querySelector(sel);
      if (el) return el;
      await sleep(100);
    }
    return null;
  };
  let tb = Date.now();
  while (Date.now() - tb < 12000 && (!window.__fm || __fm.store.booting)) {
    await sleep(120);
  }
  const uid = __fm.store.user.id;
  const dbName = 'foxinix-downloads-u' + uid;
  const idb = async () => await new Promise((resolve) => {
    const rq = indexedDB.open(dbName);
    rq.onsuccess = () => {
      const db = rq.result;
      const tx = db.transaction('files', 'readonly');
      const g = tx.objectStore('files').getAll();
      g.onsuccess = () => resolve(g.result || []);
      g.onerror = () => resolve([]);
    };
    rq.onerror = () => resolve([]);
  });
  const ck = async () => {
    const cn = await caches.keys();
    const out = {};
    for (const n of cn) {
      if (n.indexOf('foxinix-downloads') === 0) {
        const c = await caches.open(n);
        out[n] = (await c.keys()).map(x => x.url);
      }
    }
    return out;
  };
  const auto = (on) => {
    const prefs = {};
    ['video', 'image', 'audio', 'file', 'document'].forEach(t => {
      prefs[t] = {wifi: !!on, mobile: false};
    });
    localStorage.setItem('fm.dl.auto', JSON.stringify(prefs));
    localStorage.setItem('fm.dlauto.v', '2');
  };
  const openChat = async (who, mid) => {
    const item = Array.from(document.querySelectorAll('.chat-item'))
      .find(el => el.textContent.indexOf(who) >= 0);
    if (!item) return {fail: 'no encontré el chat'};
    item.click();
    const row = await wait('.msg[data-mid="' + mid + '"]', 15000);
    if (!row) return {fail: 'no encontré el mensaje'};
    row.scrollIntoView({block: 'center'});
    await sleep(900);
    return {row};
  };
  const menu = async (row) => {
    row.dispatchEvent(new MouseEvent('contextmenu',
      {bubbles: true, cancelable: true, clientX: 400, clientY: 300}));
    await sleep(300);
    return ((__fm.store.ctx && __fm.store.ctx.items) || []);
  };
  const mediaReqs = () => performance.getEntriesByType('resource')
    .filter(e => e.name.indexOf('/media/file/') >= 0)
    .map(e => e.name.split('?')[0]);
  const out = {sleep, wait, idb, ck, auto, openChat, menu, mediaReqs};
""" + extra + r"""
})()"""


def main():
    global BASE, API, ALT
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default=BASE)
    ap.add_argument("--api", default=API)
    a = ap.parse_args()
    BASE, API = a.base, a.api
    ALT = API.replace("localhost", "127.0.0.1")

    tag = uuid.uuid4().hex[:6]
    A = ct.register(BASE, f"w134a{tag}@t.fi", f"w134a{tag}")
    B = ct.register(BASE, f"w134b{tag}@t.fi", f"w134b{tag}")
    st, r = ct.dm_between(BASE, A["access"], B["access"],
                          A["user"]["username"], B["user"]["username"])
    if st not in (200, 201):
        raise SystemExit(f"✗ DM: {st} {r}")
    dm = r["chat"]["id"]
    src = SHOTS / f"w134-{tag}.txt"
    src.write_text("hola W134\n" * 40, encoding="utf-8")
    up = ct.upload(BASE, B["access"], src)
    msg = ct.send(BASE, B["access"], dm, {
        "kind": "file", "body": "", "media_id": up["id"],
        "client_msg_id": str(uuid.uuid4()),
    })
    path = up["url"].split("?")[0]
    cdn = API + path
    old = ALT + path
    print(f"· A={A['user']['username']} B={B['user']['username']} "
          f"mid={msg['id']} media={path}")

    ok, res, ev, log = ct.run_shot(BASE + "/app", SHOTS / "w134-0-sesion.png",
                                   js=sess_js(A), wait=800)
    print("· sesión:", res or "(sin jsres)", "ok=", ok)
    if not ok or not res:
        print(log[-1500:])
        raise SystemExit("✗ no se pudo inyectar la sesión")

    checks = {}

    # ---- 1) descarga desde el visor de texto -------------------------
    js = boot(r"""
  auto(false);
  await __fm.dl.clearDownloads();
  const opened = await openChat('«B»', '«MID»');
  if (opened.fail) return JSON.stringify(opened);
  const nameEl = opened.row.querySelector('.bf-name');
  if (!nameEl) return JSON.stringify({fail: 'sin nombre de archivo'});
  nameEl.click();
  const tv = await wait('.tv-download', 8000);
  if (!tv) return JSON.stringify({fail: 'no abrió el visor de texto'});
  await sleep(400);
  tv.click();
  await sleep(2500);
  const list = await __fm.dl.listDownloads();
  auto(true);   // la recarga siguiente prueba la descarga automática
  return JSON.stringify({
    phase: 'viewer',
    idb: (await idb()).map(x => ({key: x.key, name: x.name, size: x.size})),
    ck: await ck(),
    list: list.map(x => ({key: x.key, name: x.name, size: x.size})),
    dlSaved: __fm.store.dlSaved,
    toasts: __fm.store.toasts.map(t => t.msg),
  });""").replace("«B»", B["user"]["username"]).replace("«MID»", str(msg["id"]))
    ok, res, ev, log = ct.run_shot(BASE + "/app", SHOTS / "w134-1-viewer.png",
                                   js=js, wait=800, timeout=180)
    print("· visor:", res or "(sin jsres)", "ok=", ok)
    out = parse_res(res) if res else {}
    if out.get("fail"):
        print(log[-2000:])
        raise SystemExit("✗ " + out["fail"])
    idb = out.get("idb") or []
    ck = out.get("ck") or {}
    checks["visor: guarda una sola ficha"] = len(idb) == 1
    checks["visor: clave = ruta del CDN"] = bool(idb) and idb[0].get("key") == cdn
    checks["visor: no guarda con blob:"] = bool(idb) and not str(idb[0].get("key")).startswith("blob:")
    checks["visor: nombre y tamaño correctos"] = bool(idb) and \
        idb[0].get("name") == up["name"] and idb[0].get("size") == up["size"]
    checks["visor: bytes en Cache Storage"] = any(cdn in v for v in ck.values())
    checks["visor: aparece en la lista"] = len(out.get("list") or []) == 1 and \
        (out.get("list") or [{}])[0].get("key") == cdn

    # ---- 2) recarga: no se vuelve a bajar ----------------------------
    js = boot(r"""
  const opened = await openChat('«B»', '«MID»');
  if (opened.fail) return JSON.stringify(opened);
  await sleep(2500);
  const hasCdn = await __fm.dl.hasDownload('«CDN»');
  const hasPath = await __fm.dl.hasDownload('«PATH»');
  const list = await __fm.dl.listDownloads();
  const items = await menu(opened.row);
  const labels = items.map(it => it.label);
  const open = items.find(it => it.label.indexOf('Abrir archivo') >= 0);
  let viewer = null;
  if (open) {
    open.fn();
    await sleep(600);
    viewer = __fm.store.dlViewer &&
      {key: __fm.store.dlViewer.key, name: __fm.store.dlViewer.name,
       size: __fm.store.dlViewer.size};
  }
  return JSON.stringify({
    phase: 'reload', hasCdn, hasPath, labels, viewer,
    idb: (await idb()).map(x => ({key: x.key, name: x.name, size: x.size})),
    list: list.map(x => x.key), dlSaved: __fm.store.dlSaved,
    mediaReqs: mediaReqs(),
  });""").replace("«B»", B["user"]["username"]).replace(
        "«MID»", str(msg["id"])).replace("«CDN»", cdn).replace("«PATH»", path)
    ok, res, ev, log = ct.run_shot(BASE + "/app", SHOTS / "w134-2-reload.png",
                                   js=js, wait=800, timeout=180)
    print("· recarga:", res or "(sin jsres)", "ok=", ok)
    out = parse_res(res) if res else {}
    if out.get("fail"):
        print(log[-2000:])
        raise SystemExit("✗ " + out["fail"])
    checks["recarga: hasDownload(CDN) = true"] = out.get("hasCdn") is True
    checks["recarga: hasDownload(ruta) = true"] = out.get("hasPath") is True
    checks["recarga: menú ofrece abrir"] = "Abrir archivo descargado" in (out.get("labels") or [])
    checks["recarga: menú NO ofrece descargar"] = "Descargar archivo" not in (out.get("labels") or [])
    checks["recarga: la ficha sigue guardada"] = len(out.get("idb") or []) == 1
    checks["recarga: la lista la conserva"] = out.get("list") == [cdn]
    checks["recarga: abre el archivo guardado"] = (out.get("viewer") or {}).get("key") == cdn
    checks["recarga: no repite la descarga"] = out.get("mediaReqs") == []

    # ---- 3) ficha vieja con otro origen (API) ------------------------
    js = boot(r"""
  await __fm.dl.clearDownloads();
  const blob = new Blob(['legacy'], {type: 'text/plain'});
  await __fm.dl.saveDownload('«OLD»', 'legacy.txt', blob, 'document', false);
  auto(true);
  const list = await __fm.dl.listDownloads();
  return JSON.stringify({
    phase: 'legacy-prep', list: list.map(x => x.key), ck: await ck(),
  });""").replace("«OLD»", old)
    ok, res, ev, log = ct.run_shot(BASE + "/app", SHOTS / "w134-3-legacy.png",
                                   js=js, wait=800, timeout=180)
    print("· ficha vieja:", res or "(sin jsres)", "ok=", ok)
    out = parse_res(res) if res else {}
    checks["vieja: guardada con otro origen"] = out.get("list") == [old]
    checks["vieja: bytes en Cache Storage"] = any(old in v for v in (out.get("ck") or {}).values())

    js = boot(r"""
  const opened = await openChat('«B»', '«MID»');
  if (opened.fail) return JSON.stringify(opened);
  await sleep(2500);
  const hasCdn = await __fm.dl.hasDownload('«CDN»');
  const hasOld = await __fm.dl.hasDownload('«OLD»');
  const list = await __fm.dl.listDownloads();
  const items = await menu(opened.row);
  const labels = items.map(it => it.label);
  const open = items.find(it => it.label.indexOf('Abrir archivo') >= 0);
  let viewer = null;
  if (open) {
    open.fn();
    await sleep(600);
    viewer = __fm.store.dlViewer &&
      {key: __fm.store.dlViewer.key, name: __fm.store.dlViewer.name,
       size: __fm.store.dlViewer.size};
  }
  return JSON.stringify({
    phase: 'legacy-reload', hasCdn, hasOld, labels, viewer,
    list: list.map(x => x.key), dlSaved: __fm.store.dlSaved,
    mediaReqs: mediaReqs(),
  });""").replace("«B»", B["user"]["username"]).replace(
        "«MID»", str(msg["id"])).replace("«CDN»", cdn).replace("«PATH»", path).replace("«OLD»", old)
    ok, res, ev, log = ct.run_shot(BASE + "/app", SHOTS / "w134-4-legacy-reload.png",
                                   js=js, wait=800, timeout=180)
    print("· recarga vieja:", res or "(sin jsres)", "ok=", ok)
    out = parse_res(res) if res else {}
    if out.get("fail"):
        print(log[-2000:])
        raise SystemExit("✗ " + out["fail"])
    checks["vieja: hasDownload(CDN) encuentra la ruta"] = out.get("hasCdn") is True
    checks["vieja: menú ofrece abrir"] = "Abrir archivo descargado" in (out.get("labels") or [])
    checks["vieja: abre la ficha real (otro origen)"] = (out.get("viewer") or {}).get("key") == old
    checks["vieja: la lista la conserva"] = out.get("list") == [old]
    checks["vieja: no repite la descarga"] = out.get("mediaReqs") == []

    for name, good in checks.items():
        print(("  ✓ " if good else "  ✗ ") + name)
    print(f"\n{sum(checks.values())} PASS / {len(checks) - sum(checks.values())} FAIL")
    print("capturas:", SHOTS / "w134-1-viewer.png", SHOTS / "w134-2-reload.png")
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
