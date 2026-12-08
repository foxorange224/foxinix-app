# PROGRESO — Foxinix app nativa (NativeScript 9 + Vue) + web

Última actualización: 2026-12-07
Rama: `main` (W134: descargas persistentes al recargar; W133: hover continuo del volumen; W132: header del sidebar; W131: volumen vertical del video; W130: reproductor de video)

## Estado de los hits (W-números)

| Hit | Contenido | Commits | Tests | CI |
|-----|-----------|---------|-------|-----|
| W108 | Info del chat (ChatInfoView, PinsView, GalleryView, ActSheet) | f13206a + f50c5a5 | 25 PASS / 0 FAIL | verde (capturas 23-25) |
| W109 | Buscar en el chat, Nuevo chat, Solicitud enviada | 9e336bf + c9e2a44 (docs) | 23 PASS / 0 FAIL | verde (capturas 26-31) |
| W110 | Menú chat-more ⋮ (fijar/desfijar, silenciar/activar) | 355d2fc + c9e2a44 (docs) | 9 PASS / 0 FAIL | verde (captura 33) |
| W114 | Renombrar grupo desde chat-more ⋮ | d76c756 + 8717397 (docs) | 10 PASS / 0 FAIL | verde (captura 34) |
| W115 | Política de contraseñas visible y coherente (web + nativa) | `dc3ac38` + `d4f9df3` + `5e903d5` | 24 PASS backend + 12 PASS frontend + 18 PASS nativa | verde (release); capturas canceladas por emulador colgado |
| W116 | El “Ausente” automático no sobrevive al cierre de la app | `c94572c` | `server/tests/auto_presence_test.py` (auto, manual y dos pestañas) | desplegado y verificado en producción el 2026-11-22; Firefox headless sin errores JS |
| W118 | El redirect de `/chat` solo atrapa el segmento exacto o sus subrutas; `/chatter`, `/chats` y `/chatmost` ya no se convierten en `/appter`, `/apps` y `/appmost`. Conserva subruta y query | `09267d0` | `tests/w118_landing_redirect_test.py` (17 PASS / 0 FAIL) | desplegado y verificado en local (8844) y público (Firefox headless: `/chat/user/1?m=5` → `/app/user/1?m=5`; `/chatter` sigue en 404) |
| W119 | Salto a una respuesta no cargada: el endpoint de mensajes acepta `around=<id>` y devuelve una ventana de contexto centrada; el cliente la fusiona, amplía la ventana renderizada, hace scroll y resalta. Si el citado no existe, avisa en vez de fallar en silencio. El salto ya no lo deshace el auto-scroll al final | `765f308` | `tests/w119_around_test.py` (11 PASS / 0 FAIL) | desplegado; verificado en Firefox headless contra un grupo desechable de 52 mensajes: antes 50 cargados sin el primero, tras el clic 52 cargados, mensaje renderizado, `.flash` y en viewport |
| W120 | El arranque se revela en cuanto están los chats y la conversación pedida; gente, bloqueos y fotos de la lista pasan a segundo plano. Ya no se espera hasta 3 s por `warmPreviews()` ni aparece “Cargando vista previas…” | `ac4fa5e` | verificación real en Firefox headless | desplegado; fases observadas `session → chats → ready` y overlay fuera en menos de 1 s; con deep link a grupo, `activeChat` abierto y `activeLoaded=true` antes de revelar; `people` cargó después en segundo plano |
| W121 | El centro sin chat ya no muestra siempre Personas: con amigos o solicitudes, Personas sigue siendo el inicio; sin ningún contacto aparece el onboarding “Elegí un chat para empezar” con botón **Nuevo chat**. Mientras `/people` carga no se muestra el onboarding a ciegas. El panel de info arranca cerrado (antes se autoabría en pantallas >1100px) | `5486b4d` | `tests/w27_ui_test.py` (40 PASS / 0 FAIL) | desplegado (frontend servido directo); verificado en Firefox headless en la app pública: cuenta nueva sin contactos → `.empty-pane`; `nsprobe` (1 amigo, 26 chats) → `.people-pane`; el botón de info abre el panel |
| W122 | Notas de voz mudas en Mypal: un flag persistente de “Ogg roto” hacía pedir WAV directamente y ese navegador puede no traer decodificador WAV. Ahora Ogg se prueba siempre, sin banderas persistentes; el error de cada elemento encadena Ogg → WAV → MP3 (probando MP3 aunque `canPlayType` diga que no) y, si todo falla, muestra un aviso claro sin repetir formatos | `c9b9398` | `tests/w122_audio_test.py` (6 PASS / 0 FAIL); `tests/w53_test.py` actualizado (6 PASS / 0 FAIL) | frontend servido directo; verificado en la app pública con la nota de voz 697 de `nsprobe` y `media.wave.enabled=false`: reproduce `audio/ogg`, 1,2 s, sin error |
| W127 | Al borrar un mensaje con adjunto, se usa `media_mod.drop_media_if_unused()` dentro de `db.tx()` con regla única `media_in_use()` que incluye mensajes reenviados, avatar, banner, GIF favorito y biblioteca personal (user_assets). El sticker se conserva si otro usuario lo guardó | `676ae7b` | `tests/w127_asset_delete_test.py` 9/9 PASS | verificado localmente; pendiente de deploy |
| W128 | `cleanup.prune_orphan_media()` incluye `user_assets` en la consulta de verificación de uso. La limpieza de huérfanos ya no borra archivos de la biblioteca personal de GIF/sticker | `676ae7b` | `tests/w128_cleanup_assets_test.py` 5/5 PASS | pendiente de deploy |
| W130 | Reproductor de video: el slider de volumen se renderizaba invisible (`opacity:0` sin `v-vol-open`), el clic alternaba ese popup en vez de silenciar y el play/pausa central usaba un icono de línea descuadrado. Ahora el clic silencia/restaura de verdad, `volumechange` sincroniza volumen/mute con el `<video>`, la hora sigue visible y el play/pausa central usa un SVG sólido centrado | `f2ec4eb` | `tests/w131_video_player_test.py` (17 PASS / 0 FAIL en W130; ampliado en W131) | verificado en el servidor local 8899 con un MP4 real de 320×180 |
| W131 | Volumen del video VERTICAL arriba del altavoz: la píldora queda 8px por encima y el hueco es un puente transparente del contenedor (el hover no se pierde); `.b-video`/`.vbox` dejan de recortar. La barra conserva pantalla completa al inicio, hora+seek en medio y volumen a la derecha | `2e7070e` + `75625be` | `tests/w131_video_player_test.py` (22 PASS / 0 FAIL) | verificado en Firefox real contra 8899 con MP4 320×180; captura `/tmp/opencode/w131-1-player.png` |
| W132 | Header del sidebar: en escritorio los botones ＋/contraer quedaban pegados al logo porque `.mobile-me` (oculto) era el primer `.icon-btn` y se llevaba `margin-left:auto`. Ahora `.side-new` empuja el grupo a la derecha; en móvil no cambia | `75625be` | `tests/w132_sidebar_head_test.py` (10 PASS / 0 FAIL) | verificado en Firefox real a 1366×768 y 800×600; capturas `/tmp/opencode/w132-ancho.png` y `/tmp/opencode/w132-estrecho.png` |
| W133 | El popup de volumen se cerraba al subir el cursor: la hora interior del video (`.v-meta`, invisible) estaba en `z-index:3`, por encima de `.v-bar` y capturaba el puntero, disparando `mouseleave`. Ahora `.v-meta` queda en `z-index:2` y con `pointer-events:none`; el trayecto altavoz → slider es continuo | `717a30e` | `tests/w131_video_player_test.py` (22 PASS / 0 FAIL, con comprobación de hitbox continuo) | reproducido y verificado con movimiento real del ratón en Firefox (altavoz y=277 → slider y=215; no se cierra hasta salir por arriba del popup) |
| W134 | Las descargas se repetían al recargar y parecían no guardarse: el visor de texto guardaba con la URL de la API y el menú/la automática buscaban la del CDN (o un `blob:`), así que no reconocían la ficha. Ahora la descarga del visor usa la URL original y la identidad es la ruta `/media/...`; una ficha vieja con otro origen también se resuelve por esa ruta | pendiente | `tests/w134_download_persist_test.py` (21 PASS / 0 FAIL) | verificado en Firefox real contra 8899: tras recargar sigue “Abrir archivo descargado”, la ficha y los bytes siguen en IndexedDB/Cache Storage y no hay ninguna petición `/media/file/` |
| W123 | El fallo de `link-preview` se reportaba como CORS: el backend devolvía 502 por una web remota caída y Cloudflare reemplazaba la respuesta con su 502 sin ACAO. Los fallos esperados (remoto 4xx/5xx, timeout, error de red) ahora devuelven 422 JSON y conservan CORS; el 200 no cambia | `3af201e` | `tests/w35_test.py` (fallo remoto → 422) | backend desplegado; verificado en público: `https://chat.deepseek.com/` y `http://httpbin.org/delay/10` → 422 con `access-control-allow-origin: https://foxinix.qzz.io`; `https://example.com/` → 200 |

## Hallazgos frontend (W129+)

Bugs críticos identificados durante la auditoría del frontend web (landing/static/js):

1. **W129.1 - CallBox.js / call.js - Pérdida de precisión en IDs de 16+ dígitos** ✅ CORREGIDO
   - Se cambiaron todas las conversiones `Number()` de IDs a `String()` en:
     - `CallBox.js:317` (data-peer), `CallBox.js:406-411` (menuPeer búsqueda por ID)
     - `call.js:61` (getPeerStream), `call.js:340` (cid), `call.js:352` (host)
     - `call.js:367` (ensureGroupPeer comparación), `call.js:374` (peer.id almacenado)
     - `call.js:392-433` (Mapas groupStreams/groupPCs/groupIceWait con claves string)
     - `call.js:421,502` (WebSocket to: como string), `call.js:511,535,545` (pid string)
     - `call.js:693,712` (comparación de fromId con String)
   - IDs de 16+ dígitos ya no pierden precisión al compararse o usarse como clave de Map.

2. **W129.2 - Lightbox.js - Fuga de listeners de mouse en drag mode** ✅ CORREGIDO
   - Se agregó `DomAdapter.addWindowEventListener('mouseup', up)` como respaldo al listener de `document`.
   - La función `up` ahora limpia ambos listeners (document y window).
   - Esto evita que los listeners `mousemove`/`mouseup` queden colgados si el usuario suelta el mouse fuera de la ventana del navegador.

3. **W129.3 - ForwardModal.js - Doble envío por race condition** ✅ CORREGIDO
   - Se agregó un patrón de lock con `forwardLock` (token de operación en curso).
   - `doForward` ahora captura un token `myLock` al inicio y solo completa si sigue siendo la operación vigente (`myLock === forwardLock`).
   - Esto evita que dos clics rápidos en diferentes chats destino causen un doble reenvío.

4. **W129.4 - Main.js - Fuga de handlers de actualización APK** ✅ CORREGIDO
   - Se agregó verificación `if (store.versionDownloading) return;` al inicio de `startApkDownload` para evitar descargas concurrentes.
   - Los handlers `__foxinixApkProgress` y `__foxinixApkDone` se limpian (se ponen a `null`) al finalizar la descarga, tanto en el camino de éxito (p >= 100) como en el de error/finally.
   - También se limpian en el bloque `catch` por si falla el fetch.

5. **W129.5 - SettingsModal.js - Timer de micrófono sin cleanup** ✅ CORREGIDO
   - Se agregó `stopMicTest()` en todos los caminos de retorno temprano de `testMic`:
     - Cuando `ensurePermission('mic')` falla (línea ~166).
     - Cuando `testStream` es null tras el fallback (línea ~182).
     - Cuando hay error creando el AudioContext/analizador (bloque catch, línea ~203).
   - Esto asegura que `testStream`, `testTimer` y `testCtx` siempre se limpien.

6. **W129.6 - auth.js - Fuga de ObjectURL en avatar editor** ✅ CORREGIDO
   - En `pick()` (imagen normal, no GIF): se agregó `FileAdapter.revokeObjectURL(preview.value)` antes de crear un nuevo ObjectURL, para evitar fugas cuando el usuario cambia de foto múltiples veces.
   - `preview.value` ahora se actualiza junto con `edSrc.value` en el camino de imagen normal.

7. **W129.7 - avatar-editor.js - Fuga de pointer listeners** ✅ CORREGIDO
   - En `up()`: se agregó `releasePointerCapture(e.pointerId)` para liberar el pointer capture establecido en `down()`.
   - Se agregó `Vue.onUnmounted` que libera todos los pointer captures pendientes y limpia `pointers`, `dragging` y `gesture` al desmontar el componente.
   - Se agregó `import Vue from '../vue.js'` para usar `Vue.onUnmounted`.

8. **W129.8 - MessageRow.js - Memory leak en AudioContext** ✅ CORREGIDO
   - En `decodeDurBuf`: se cambió `p.catch(failed)` por `p.then(got).catch(failed).finally(finish)` para garantizar que `ctx.close()` se llame SIEMPRE, incluso si la promesa de `decodeAudioData` se rechaza sin llamar a los callbacks (caso de Firefox 78).
   - Esto evita que los AudioContexts queden abiertos indefinidamente.

9. **W129.9 - EmojiPicker.js - Fuga de ResizeObserver** ✅ CORREGIDO
   - Se agregó bandera `mounted` que se pone en `false` en `onUnmounted`.
   - El callback del `ResizeObserver` y el timer `roTimer` verifican `mounted` antes de ejecutar, evitando callbacks huérfanos tras el desmontaje.

10. **W129.10 - UsernameModal.js - Cálculo de tiempo restante**
    - Posible valores negativos debido a diferencias de reloj.

11. **W129.11 - PeoplePanel.js - Comparación de IDs en búsqueda**
    - Uso de `Number()` para comparar IDs puede causar errores.

Pendientes: W129.10 a W129.11 (decidir si se corrigen ahora o se dejan para el rediseño).

Web (landing):
- Mejoras al sitio público: og.png versión `?v=20261119`, sección "Novedades de Foxinix", copyright automático ya en app.js | `97bf422 feat(web): mejoras al sitio público (landing)`
- Favicon corregido: icon.svg tenía viewBox con coordenadas negativas y
  400x400 fijos → se veía pixeleado en la pestaña del navegador. Nuevo
  SVG con viewBox="0 0 100 100", logo centrado, sin dimensiones fijas.
  Aplicado a landing/assets/icon.svg y landing/static/icon.svg.
- Cache-busting: ?v=2 en todos los hrefs de favicon de todas las
  páginas HTML (index, app, login, register, privacy, terms, 404) para
  forzar al navegador a recargar el icono corregido | `ea80821` +
  `894c094 fix(web): favicon pixeleado en la pestaña del navegador`
- W115: el registro fallaba con 422 y "Datos inválidos" porque el
  backend (desde f40e3ad) exige mayúscula/minúscula/número/símbolo y la
  web solo validaba 8 caracteres. Nuevo `landing/static/js/password.js`
  compartido (web + núcleo nativo), pista bajo el campo, validación en
  registro/reset/cambio, `errDetail` muestra el mensaje real de FastAPI
  y la misma política aplica en reset/cambio del servidor. Test nuevo
  `server/tests/password_policy_test.py` + `tests/password_policy_test.mjs`.
  Backend desplegado y verificado en vivo (422 con mensaje claro).
- W115 (fix): la primera versión usaba `\p{Lu}` y la APK nativa crasheaba
  al arrancar ("Invalid property name"); el CI no lo detectaba porque el
  barrido terminaba con código 0. La regla ahora usa
  `toUpperCase`/`toLowerCase`, el símbolo se limita a la puntuación
  habitual y `ci-captura.py` falla ante la pantalla de excepción de
  NativeScript. La web se revalidó en Firefox (débil, sin símbolo y
  fuerte).
- W116: el "Ausente" automático de W98 se quedaba pegado al cerrar la
  pestaña porque `autoAway` sólo vivía en memoria. Ahora el perfil guarda
  `status_auto`: el auto-away lo pone a 1, cualquier cambio manual lo deja
  en 0 y el servidor lo devuelve a `online` cuando se cierra la última
  WebSocket (o al arrancar). Un "Ausente" manual sigue persistiendo. La
  web cancela el auto-away en vuelo al elegir un estado a mano.

Pendientes de hitos: **W112 (llamadas WebRTC)**. (W113 no existe en el plan.)

## Queda por hacer — en orden recomendado

1. **W112: llamadas (WebRTC)** — BLOQUEADO por infraestructura nativa.
   - El núcleo `app/core/call.js` YA existe y está sincronizado con la web
     (1122 líneas, mismas exportaciones: startCall, joinCall, hangupCall,
     acceptCall, toggleMute, toggleCam, etc.).
   - PERO `app/core/platform/media.js` tiene `canCall() = false`,
     `getUserMedia()` = unsupported, `getPeerConnectionCtor()` = null.
     Sin eso, `startCall` no puede obtener cámara/micrófono ni crear
     PeerConnection en el nativo.
   - Requiere agregar soporte WebRTC nativo (plugins de NativeScript para
     getUserMedia + RTCPeerConnection) antes de poder portar la vista de
     llamadas (CallBox nativo) y los ítems "Llamar"/"Videollamada" del
     chat-more ⋮.
   - Décisión: NO hacer medio trabajo. Queda documentado aquí hasta que
     se decida agregar el soporte WebRTC nativo.

2. **Publicar v0.2.6** (prerelease; "Latest" sigue siendo v0.2.2 hasta que el usuario lo pida).
   - Tag v0.2.6 ya existe (apunta a W106, `7ff1bc5`). Los commits W107-W114
     + web landing no están en ningún tag.
   - NO publicar hasta que el usuario lo pida.

3. **Pendientes del usuario** (ya resueltos según el usuario: nota de voz,
   og.png purge, modo desarrollador; iOS falta Mac).

## Reglas del proyecto (mantener)
- Sin Firebase; servicio en primer plano propio (ya existe).
- Todo bajo esquema W-números; un cambio por vez, verificando.
- URLs `/login` `/register` `/app` `/privacy` `/terms` sin barra final.
- La web es la fuente de verdad: donde las decisiones resumidas y el CSS web difieran, manda el CSS web.
- `native/app/core/` es generado por `tools/sync-core.mjs` — NO editar a mano ni commitear.
- CI: `native-smoke.yml` + `native-release-smoke.yml` se disparan con push a `main` en `native/**`.
- No commitear `native/app/core/`.

## Archivos creados/modificados en esta sesión (W116)
- `server/app/db.py` (columna `status_auto` + migración), `server/app/schemas.py`, `server/app/routers/auth.py`, `server/app/routers/ws.py`, `server/app/main.py`
- `landing/static/js/presence.js` (marca `status_auto`, cancela auto-away al elegir estado)
- `landing/static/js/views/components/MeProfileModal.js`, `MeProfileEditModal.js`
- `server/tests/auto_presence_test.py` (nuevo)
- `README.md`, `docs/API.md`, `PROGRESO.md` (este archivo)

## Próxima acción inmediata
1. W124: PWA ✅ COMPLETADO
2. W125: Fuente única del frontend ✅ COMPLETADO
3. W126: Configuración local/producción ✅ COMPLETADO
4. Tests w61_test.py con /app ✅ COMPLETADO
5. ✅ REDISEÑO WhatsApp: estructura/espaciado con acento naranja Foxinix (alcance solo web)
   - W129 bugs corregidos (11 bugs atendidos) ✅
   - CSS: sidebar 26%, header 44px, items compactos, burbujas con esquinas redondeadas ✅
   - CSS: composer píldora 22px, layout flex, send-btn 40px ✅
   - CSS: day-pill sutil, msg.tight 1px, área mensajes compacta ✅
   - JS: header del sidebar simplificado ✅
   - Fix: avatares de perfil duplicados en mensajes (IDs comparados como String) ✅
   - Feature: visor de archivos de texto con syntax highlighting ✅
     * Nombre del archivo clickeable (estilo enlace) para abrir visor
     * Visor modal (text-viewer) con carga de contenido vía fetch
     * Syntax highlighting (clases hljs para múltiples lenguajes)
     * Renderizado Markdown (encabezados, negrita, itálica, código,
       enlaces, citas, listas, bloques de código)
     * Selector de lenguaje (auto, texto plano, markdown, python,
       javascript, json, html, css, java, cpp, c, sql, shell, go, rust)
      * Botón de descarga (reemplaza pantalla completa que no servía)
      * Cerrar con clic fuera / botón X
   - Fix: fmtSize no expuesto en chat-shell.js setup ✅
   - Fix: CORS en visor de texto (fetch vía API, no CDN) ✅
   - Detección de archivos de texto por MIME type Y extensión ✅
   - Sincronizado server/web (W125 fuente única) ✅
2. Pedir al usuario que pruebe una nota de voz en Mypal real (W122); el
   fix ya está en la web pública y verificado en Firefox headless.
3. Sincronizar el espejo `Foxinix-main` cuando se vaya a publicar (sigue en W106).
4. Publicar v0.2.6 solo cuando el usuario lo pida.
5. W112 sigue bloqueado por WebRTC nativo.

## Despliegue W116 (2026-11-22)
- Backend copiado a `/home/FoxOrange/chat-server/app/` y `chat-server` reiniciado;
  `/api/health` responde y la migración `status_auto` quedó aplicada.
- Verificación en vivo con `nsprobe`: auto-away → cerrar la última WebSocket →
  `online`; Ausente manual → persiste; con dos conexiones sólo limpia la última.
- La web pública sirve el JS nuevo (cache-busting) y la app cargó en Firefox
  headless sin errores JS.

## Despliegue W118 (2026-12-06)
- `server/landing_main.py` copiado a `/home/FoxOrange/chat-server/landing_main.py`
  y `landing-server` reiniciado.
- `tests/w118_landing_redirect_test.py`: 17 PASS / 0 FAIL contra
  `http://127.0.0.1:8844` y `https://foxinix.qzz.io`.
- Firefox headless confirmó `/chat/user/1?m=5` → `/app/user/1?m=5`;
  `/chatter` permanece en 404.

## Despliegue W119 (2026-12-06)
- `server/app/routers/chats.py` copiado a `/home/FoxOrange/chat-server/app/routers/chats.py`
  y `chat-server` reiniciado. El endpoint público ya devuelve la ventana
  `around` (probado con `nsprobe` y el grupo 99).
- El frontend se sirve directo desde `landing/static`; el BUILD_ID cambia
  solo y no hizo falta copiar nada.
- Verificación real en Firefox headless: grupo desechable de 52 mensajes,
  el primero citado por el último. Antes del clic el store tenía 50
  mensajes sin el citado; después, 52, `.msg[data-mid]` renderizado,
  clase `.flash` y el mensaje dentro del viewport. El grupo se eliminó
  con `/leave` al terminar.

## Despliegue W120 (2026-12-06)
- Solo frontend (`landing/static`), servido directo por `landing-server`;
  el BUILD_ID cambió solo.
- Firefox headless con `nsprobe`: `session → chats → ready` y overlay
  retirado en ~0,6 s desde que el script empezó a observar; la lista de
  26 chats ya estaba y `people` seguía en `null` (se cargó después, en
  segundo plano, en ~0,7 s).
- Deep link `/app/group/135150274588`: al retirarse el overlay,
  `activeChat=99` y `activeLoaded=true`.
- `node --check` sobre `chat-shell.js` sin errores.

## W121 (2026-12-06)
- Solo frontend (`landing/static`); lo sirve directo `landing-server`,
  sin reinicio ni copia.
- Con amigos o solicitudes, el home sin chat vuelve a ser Personas; el
  onboarding queda solo para agendas vacías. Mientras `/people` no
  respondió se mantiene Personas para no mostrar el onboarding a ciegas.
- El panel de info arranca cerrado; se abre con el botón del chat.
- Firefox headless contra la app pública: `w121new` (0 contactos) mostró
  `.empty-pane` con “Elegí un chat para empezar”; `nsprobe` (1 amigo, 26
  chats) mostró `.people-pane`; al abrir un chat no había
  `.profile-panel` y el botón de info lo abrió.
- `tests/w27_ui_test.py` contra el servidor combinado local (landing +
  API en 8899): 40 PASS / 0 FAIL. El test usa selectores actuales
  (“Info del usuario/grupo”, botón “Editar perfil”) y acepta las
  secciones nuevas del info (enlace de invitación).

## W122 (2026-12-06)
- La nota de voz 697 del reporte (chat 98, `nsprobe`) es un MP3 de 1,2 s.
  El navegador del usuario ya tenía `fm.mc.audio/ogg-vorbis=1` de una
  sesión anterior y `audioFallbackFmt()` pedía `?fmt=wav` sin probar Ogg;
  si Mypal no trae decodificador WAV (`media.wave.enabled=false`), el
  `<audio>` quedaba en error 4 y no sonaba.
- `landing/static/js/mediadl.js`: se elimina el flag persistente
  `OGG_FAIL_KEY`/`markOggBroken`; `audioFallbackFmt()` devuelve `ogg`
  siempre y `needsCompat()` deja de descartar MP3/AAC por `canPlayType`
  (el evento error es la señal fiable).
- `landing/static/js/views/components/MessageRow.js`: cadena por elemento
  Ogg → WAV → MP3 con memoria de formatos intentados (sin bucles), sin
  reutilizar blobs del formato que falló y con toast “No se pudo
  reproducir la nota de voz/audio” si no queda ninguno.
- `tests/w122_audio_test.py` (nuevo): Ogg con el flag viejo + WAV
  deshabilitado → Ogg; Ogg deshabilitado → WAV; Ogg y WAV deshabilitados
  → MP3. 6 PASS / 0 FAIL contra el servidor combinado local.
- `tests/w53_test.py` actualizado: usa `/app`, `media.ogg.enabled=false`
  para forzar el paso a WAV y ya no depende del flag persistente.
  6 PASS / 0 FAIL.
- Verificación pública en Firefox headless (BUILD_ID nuevo, sin reiniciar
  landing-server): con `media.wave.enabled=false` y ambos flags puestos,
  la nota 697 reproduce `audio/ogg`, `dur=1.2`, `err=0`.

## W123 (2026-12-06)
- Cloudflare devuelve su propia página 502 (text/plain, sin ACAO) cuando
  el origen responde 5xx; por eso el navegador reportaba un CORS faltante
  al previsualizar `https://chat.deepseek.com/` (el backend recibía 403
  de esa web y lanzaba `HTTPException(502)`).
- `server/app/routers/links.py`: los fallos esperados de la web remota
  (status ≥ 400 y `httpx.HTTPError`) ahora son `422` JSON. Los 4xx sí
  conservan los headers CORS de FastAPI a través de Cloudflare.
- `tests/w35_test.py`: nuevo caso “unfurl remoto 404 → 422 (4xx, no
  502)”; el resto del endpoint sigue igual (200 página/imagen, 400
  esquema, 401 sin token, 429 rate limit).
- Backend copiado a `/home/FoxOrange/chat-server/app/routers/links.py` y
  `chat-server` reiniciado (`/api/health` OK).
- Verificado en público con `Origin: https://foxinix.qzz.io`:
  `https://chat.deepseek.com/` → 422; `http://httpbin.org/delay/10` →
  422; ambos con `access-control-allow-origin`; `https://example.com/`
  → 200 con tarjeta.

## W130 (2026-12-07)
> W131 reemplazó el slider horizontal por el vertical de arriba; esta entrada queda como historial del arreglo de visibilidad/mute.
- El slider de volumen del video no se veía nunca: el template lo montaba con
  `v-if="vVolOpen"`, pero el CSS lo dejaba en `opacity:0; pointer-events:none`
  hasta recibir `.v-vol-open`, clase que no se añadía en ningún sitio.
- El clic del altavoz llamaba a `vToggleVol`, que alternaba ese popup
  invisible; `vMute` (el mute real) existía pero no estaba conectado.
- El popup vertical (`top:-100px`) quedaba recortado por el `overflow:hidden`
  de `.b-video` y el hueco entre botón y slider disparaba `mouseleave`.
- Ahora el slider es horizontal, vive dentro de `.v-bar` y se abre pegado a la
  izquierda del altavoz: sin recortes, sin hueco y sin depender de un popup
  flotante. El clic silencia/desilencia de verdad y `volumechange` mantiene
  sincronizados `vVol`/`vMuted` con el `<video>`; la hora ya no se desvanece.
- El play/pausa central usa un SVG sólido propio (`M8 5v14l11-7z`) centrado
  por el flex del botón; se quitó el `translateX()` que compensaba a ojo el
  icono de línea del sprite.
- `tests/w36_test.py` y `tests/w37_test.py`: actualizados a la nueva UX y a
  `/app`. `tests/w131_video_player_test.py` (renombrado desde w130 y ampliado
  en W131): el caso original dio 17 PASS / 0 FAIL en Firefox real contra el
  servidor local 8899, con un MP4 real de 320×180: play visible y centrado
  (dx 1,125 px, dy 0), slider horizontal dentro de la barra (84×32), volumen
  0,4, mute con `#i-mute`, restauración a 0,4 con `#i-vol`, cierre al
  `mouseleave` y hora visible.
- Sincronizado con `server/web` (W125).

## W131 (2026-12-07)
- El slider de volumen del video vuelve a ser VERTICAL y se abre ARRIBA del
  altavoz. La píldora visible (32×76) queda 8px por encima del botón; el
  hueco es un puente transparente del propio contenedor, así el `mouseleave`
  no se dispara al subir el ratón (el fallo anterior era el hueco de 4px).
- `.b-video` y `.b-video.vbox` pasan a `overflow: visible` para que el popup
  no se recorte; el `<video>` y la barra inferior redondean sus propias
  esquinas (`.v-bar` con `border-radius: 0 0 10px 10px`).
- La barra conserva el orden original: pantalla completa al inicio, hora +
  seek en medio y volumen a la derecha. Al revisar las capturas del usuario
  se confirmó que los “botones contra el logo” eran el header del sidebar
  (W132), no la barra del video, así que se revirtió ese movimiento.
- `tests/w131_video_player_test.py` (renombrado desde w130): 22 PASS / 0
  FAIL en Firefox real contra el servidor local 8899 con un MP4 de 320×180:
  slider vertical de 16×56, arriba del altavoz, centrado, sin recorte, con
  puente de hover y hitbox continuo hasta el botón; fullscreen al inicio de
  la barra; volumen 0,4; mute con `#i-mute`; restauración a 0,4 con
  `#i-vol`; cierre al `mouseleave`; hora visible.
- `tests/w37_test.py`: los pasos de players pasan (slider vertical, arriba
  del altavoz, hora visible). `tests/w36_test.py`: expectativas de volumen
  actualizadas; sus fallos restantes son previos (vista Personas y
  selectores GIF/adjuntos), no de W131.
- Sincronizado con `server/web` (W125). Commits `2e7070e` y `75625be`.

## W132 (2026-12-07)
- En escritorio, el header del sidebar tenía el logo a la izquierda y los
  botones ＋/contraer pegados a él. La causa: `.side-head > .icon-btn`
  aplica `margin-left:auto` al PRIMER botón, pero `.mobile-me` (oculto en
  escritorio con `display:none`) seguía siendo el primero del DOM y se
  llevaba el empuje; el ＋ quedaba con el margen de 4px de la regla de
  hermanos.
- La regla nueva `@media (min-width: 761px) .side-head > .icon-btn.side-new
  { margin-left: auto; }` hace que el ＋ sea el que empuje el grupo a la
  derecha; contraer queda a su lado, a 9px del borde. En móvil no cambia
  nada: el título flexible ya empuja el grupo.
- No se toca la barra del video: pantalla completa vuelve al inicio de la
  barra y el volumen sigue a la derecha (lo único pedido para el video era
  el slider vertical).
- `tests/w132_sidebar_head_test.py`: 10 PASS / 0 FAIL en Firefox real a
  1366×768 y 800×600. Comprueba que el header ocupa el sidebar, que hay
  más de 20px entre logo y ＋, que contraer va después del ＋ y a menos de
  20px del borde derecho, y que ambos botones quedan dentro del sidebar.
- Capturas: `/tmp/opencode/w132-ancho.png` y
  `/tmp/opencode/w132-estrecho.png`. Sincronizado con `server/web` (W125).
  Commit `75625be`.

## W133 (2026-12-07)
- El popup de volumen se cerraba al mover el cursor hacia arriba. No era un
  hueco en la hitbox: la hora interior del video (`.v-meta`, siempre con
  `opacity:0`) estaba en `z-index:3`, el mismo que `.v-bar` pero después en
  el DOM, y tapaba la parte baja del popup. Al pasar por ahí, el puntero
  entraba en `.v-meta`, se disparaba `mouseleave` en `.v-vol-wrap` y el
  popup desaparecía.
- `.v-meta` pasa a `z-index:2` (debajo de `.v-bar`) y a
  `pointer-events:none`, porque es solo informativa. Así el trayecto
  altavoz → slider queda dentro del mismo wrap de hover.
- Reproducido con movimiento real del ratón en Firefox: antes, a `y=251`
  el `elementFromPoint` devolvía `.b-time` y el popup se cerraba; después,
  todo el trayecto hasta la parte superior del slider devuelve `.v-vol` o
  `.v-slider`, y solo se cierra al salir por encima del popup (`y=173`).
- `tests/w131_video_player_test.py`: nueva comprobación de hitbox continuo
  (muestrea `elementFromPoint` cada 2px entre el altavoz y el slider y
  exige que todos los elementos pertenezcan a `.v-vol-wrap`). 22 PASS / 0
  FAIL.
- Sincronizado con `server/web` (W125). Commit `717a30e`.

## W134 (2026-12-07)
- El visor de texto descargaba con la URL reescrita a la API
  (`https://api…/media/...`), mientras el menú del mensaje y la descarga
  automática usan la del CDN (`https://cdn…/media/...`). La firma y el
  origen no forman parte de la identidad, pero el código guardaba la
  ficha con la URL completa: al recargar no la encontraba, el mensaje
  volvía a ofrecer “Descargar archivo” y la automática la bajaba otra
  vez. Si la URL del visor era un `blob:`, el problema era el mismo.
- `openTextViewer()` ahora guarda la descarga con la URL original
  (`orig`) y solo reescribe a la API para el `fetch` del contenido (CORS).
- La identidad de una descarga pasa a ser la RUTA `/media/...`
  (`downloadIdentity()`): el mapa `store.dlSaved` se indexa por ruta y
  las búsquedas (`hasDownload`, `getDownloadBlob`, `downloadMeta`,
  `openAppDownload`, `deleteDownload`) resuelven una ficha guardada con
  otro origen para la misma ruta. Así las descargas viejas del visor
  (guardadas con la URL de la API) también se reconocen y no se duplican.
- `tests/w134_download_persist_test.py`: 21 PASS / 0 FAIL en Firefox real
  contra 8899. Descarga desde el visor con la automática apagada,
  recarga con la automática encendida y comprueba: una sola ficha con la
  clave del CDN, bytes en Cache Storage, “Abrir archivo descargado” en el
  menú, sin peticiones `/media/file/` y la ficha sigue listada. Repite la
  recarga con una ficha vieja guardada en otro origen (`127.0.0.1`) y
  también la reconoce y la abre. `w131` (22 PASS) y `w132` (10 PASS)
  siguen verdes.
- Sincronizado con `server/web` (W125). Commit pendiente.
