/* The palace's sounds (r26d), on Brendan's page (web/brendan.html) or on its own (web/audio.html, data-ready="yes":
 * this script then says the page is ready). client/audio.lua sends
 *   audio:play   { id, url, rel, gain, pan, offset, preload }  -- url: open77://crystal_palace/<file>; rel: ../<file>
 *   audio:update { id, gain, pan }                             -- a 3D sound kept in place (gain 0..1, pan -1..1)
 *   audio:stop   { id }
 * and this page answers audio:state { id, status: playing | paused (decoded, not played) | ended | stopped | error,
 * duration, cached, ms (from the ask to the sound), via (open77 | relative), error } -- plus audio:hello { state, rate }
 * once, audio:context { state } when its Web Audio starts or stops, and audio:log.
 * Each clip is fetched (open77://, else by its path relative to this page) and decoded once and kept (the last MAX_KEPT).
 * The AudioContext is resumed before every sound and on any click or key on the page (a browser may want one first). */
(function () {
  "use strict";
  var O = window.Open77;
  var MAX_KEPT = 64;
  var RESUME_WAIT_MS = 1500;
  var me = document.currentScript;
  var SAY_READY = !!(me && me.getAttribute("data-ready") === "yes");
  function emit(ev, payload) { try { if (O && O.emit) O.emit(ev, payload || {}); } catch (e) { /* no bridge */ } }
  function log(text) { emit("audio:log", { text: String(text).slice(0, 300) }); }
  function num(v, lo, hi, dflt) { v = Number(v); if (!isFinite(v)) return dflt; return Math.max(lo, Math.min(hi, v)); }
  function msg(e) { return String(e && e.message ? e.message : e); }

  var AC = window.AudioContext || window.webkitAudioContext;
  var ctx = null, ctxError = null;
  try { ctx = new AC(); } catch (e) { ctxError = "no_web_audio: " + msg(e); }

  var kept = new Map();      // url -> { promise, at, via }
  var live = new Map();      // id -> { src, gain, pan }
  var stopped = new Set();   // ids stopped while still loading
  var said = false;          // audio:hello sent

  function resume() {
    if (!ctx) return Promise.reject(new Error(ctxError || "no_web_audio"));
    if (ctx.state === "running") return Promise.resolve();
    return new Promise(function (ok, bad) {
      var done = false;
      var timer = setTimeout(function () { if (!done) { done = true; bad(new Error("audio_blocked: " + ctx.state)); } }, RESUME_WAIT_MS);
      ctx.resume().then(function () {
        if (done) return;
        done = true; clearTimeout(timer);
        if (ctx.state === "running") ok(); else bad(new Error("audio_blocked: " + ctx.state));
      }, function (e) { if (!done) { done = true; clearTimeout(timer); bad(new Error("audio_blocked: " + msg(e))); } });
    });
  }

  function get(u) {
    return fetch(u).then(function (r) {
      if (!r.ok) throw new Error("fetch_failed: HTTP " + r.status);
      return r.arrayBuffer();
    }, function (e) {
      throw new Error("fetch_failed: " + msg(e));
    });
  }

  function decode(url, rel) {
    var k = kept.get(url);
    if (k) { k.at = Date.now(); return { promise: k.promise, cached: true, entry: k }; }
    var entry = { at: Date.now(), via: "open77" };
    entry.promise = get(url).catch(function (e1) {
      if (!rel) throw e1;
      return get(rel).then(function (b) { entry.via = "relative"; return b; }, function (e2) {
        throw new Error(msg(e1) + " (and by its relative path: " + msg(e2).replace(/^fetch_failed: /, "") + ")");
      });
    }).then(function (b) {
      return new Promise(function (ok, bad) {
        ctx.decodeAudioData(b, ok, function (e) { bad(new Error("decode_failed: " + (e && e.message ? e.message : "bad audio"))); });
      });
    });
    kept.set(url, entry);
    entry.promise.catch(function () { if (kept.get(url) === entry) kept.delete(url); });
    if (kept.size > MAX_KEPT) {
      var oldest = null;
      kept.forEach(function (v, key) { if (key !== url && (!oldest || v.at < oldest[1].at)) oldest = [key, v]; });
      if (oldest) kept.delete(oldest[0]);
    }
    return { promise: entry.promise, cached: false, entry: entry };
  }

  function state(id, status, extra) {
    var m = { id: id, status: status };
    if (extra) Object.keys(extra).forEach(function (k) { m[k] = extra[k]; });
    emit("audio:state", m);
  }

  function play(m) {
    var id = String(m.id || "");
    var url = String(m.url || "");
    if (!id || url.indexOf("open77://") !== 0) { state(id, "error", { error: "bad_request" }); return; }
    var t0 = Date.now();
    if (!ctx) { state(id, "error", { error: ctxError || "no_web_audio" }); return; }
    var d = decode(url, m.rel ? String(m.rel) : "");
    Promise.all([d.promise, m.preload ? Promise.resolve() : resume()]).then(function (res) {
      var buf = res[0];
      if (stopped.has(id)) { stopped.delete(id); return; }
      if (m.preload) {
        state(id, "paused", { duration: buf.duration, cached: d.cached, ms: Date.now() - t0, via: d.entry.via });
        return;
      }
      var src = ctx.createBufferSource();
      src.buffer = buf;
      var gain = ctx.createGain();
      gain.gain.value = num(m.gain, 0, 1, 1);
      var pan = ctx.createStereoPanner ? ctx.createStereoPanner() : null;
      src.connect(gain);
      if (pan) { pan.pan.value = num(m.pan, -1, 1, 0); gain.connect(pan); pan.connect(ctx.destination); }
      else gain.connect(ctx.destination);
      var s = { src: src, gain: gain, pan: pan };
      live.set(id, s);
      src.onended = function () {
        if (live.get(id) === s) { live.delete(id); state(id, "ended", { duration: buf.duration }); }
      };
      src.start(0, num(m.offset, 0, buf.duration, 0));
      state(id, "playing", { duration: buf.duration, cached: d.cached, ms: Date.now() - t0, via: d.entry.via, context: ctx.state });
    }).catch(function (e) {
      stopped.delete(id);
      state(id, "error", { error: msg(e) });
    });
  }

  function update(m) {
    var s = live.get(String(m.id || ""));
    if (!s) return;
    var t = ctx.currentTime;
    if (m.gain !== undefined) s.gain.gain.setTargetAtTime(num(m.gain, 0, 1, 1), t, 0.05);
    if (s.pan && m.pan !== undefined) s.pan.pan.setTargetAtTime(num(m.pan, -1, 1, 0), t, 0.05);
  }

  function stop(m) {
    var id = String(m.id || "");
    var s = live.get(id);
    if (!s) { stopped.add(id); return; }
    live.delete(id);
    s.src.onended = null;
    try { s.src.stop(); } catch (e) { /* already stopped */ }
    state(id, "stopped", {});
  }

  var handlers = { "audio:play": play, "audio:update": update, "audio:stop": stop };
  if (O && O.on) {
    Object.keys(handlers).forEach(function (ev) {
      O.on(ev, function (payload) {
        try { handlers[ev](payload || {}); } catch (e) { log("handler " + ev + ": " + msg(e)); }
      });
    });
  }
  if (ctx) {
    ctx.onstatechange = function () { if (said) emit("audio:context", { state: ctx.state }); };
    // a browser that wants a click or a key first: any on this page starts the sound
    ["pointerdown", "mousedown", "keydown", "touchstart"].forEach(function (ev) {
      window.addEventListener(ev, function () { if (ctx.state !== "running") ctx.resume().catch(function () {}); }, true);
    });
  }
  window.PalaceAudio = { live: live, kept: kept, context: function () { return ctx; } };
  if (SAY_READY && O && O.ready) O.ready();
  if (ctx) {
    resume().then(function () { said = true; emit("audio:hello", { state: ctx.state, rate: ctx.sampleRate }); },
                  function (e) { said = true; emit("audio:hello", { state: ctx.state, rate: ctx.sampleRate, waiting: msg(e) }); });
  } else {
    said = true;
    emit("audio:hello", { state: "none", rate: 0, error: ctxError });
  }
})();
