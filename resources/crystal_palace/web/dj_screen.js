/* r37: the DJ booth's screens as a web page (web/dj_screen.html): what client/djbooth.lua puts on a booth screen when its
 * NativeUI document draws nothing on this game. The game sends
 *   dj:kind  { kind: "now" | "viz" | "zones" }   which layout this page is
 *   dj:now   { badge, live, wait, clock, title, artist, pos, dur, pct, place, vol, by, next }   (r37.1: next)
 *   dj:viz   { state, live, foot, ring, ring2 }
 *   dj:bars  { bars: [0..100], refl: [0..100] }   (15 a second)
 *   dj:zones { here, rows: [{ name, what, fx, vol, on, mute, here }], foot }
 * The page answers dj:hello { ua } once it runs (the game then sends its kind and the last models again) and dj:log on a
 * failure. Every text goes in as text (never as markup). */
(function () {
  "use strict";
  var O = window.Open77;
  function emit(ev, payload) { try { if (O && O.emit) O.emit(ev, payload || {}); } catch (e) { /* no bridge */ } }
  function msg(e) { return String(e && e.message ? e.message : e); }
  var kind = "now";
  try {
    var q = String(window.location.search || "").match(/[?&]kind=(now|viz|zones)/);
    if (q) kind = q[1];
  } catch (e) { /* no query */ }

  function show(k) {
    kind = k;
    ["now", "viz", "zones"].forEach(function (id) {
      var el = document.getElementById(id);
      if (el) el.className = "layout" + (id === k ? " on" : "");
    });
  }
  function texts(root, m) {
    var nodes = root.querySelectorAll("[data-k]");
    for (var i = 0; i < nodes.length; i++) {
      var el = nodes[i], key = el.getAttribute("data-k");
      if (m[key] === undefined || m[key] === null) continue;
      var t = String(m[key]);
      if (el.textContent !== t) el.textContent = t;
    }
  }
  function bars(root, name, values) {
    var box = root.querySelector('[data-bars="' + name + '"]');
    if (!box || !values || !values.length) return;
    while (box.children.length < values.length) box.appendChild(document.createElement("div"));
    while (box.children.length > values.length) box.removeChild(box.lastChild);
    for (var i = 0; i < values.length; i++) {
      var h = Math.max(0, Math.min(100, Number(values[i]) || 0));
      box.children[i].style.height = h + "%";
    }
  }
  function now(m) {
    var root = document.getElementById("now");
    texts(root, m);
    var b = root.querySelector(".badge");
    if (b) b.className = "badge" + (m.live ? " live" : (m.wait ? " wait" : ""));
    var f = root.querySelector(".fill");
    if (f) f.style.width = Math.max(0, Math.min(100, Number(m.pct) || 0)) + "%";
  }
  // dj:viz comes in two halves: the labels twice a second { state, live, foot } and the rings with the bars { ring, ring2 }:
  // each sets only what it carries (the rings' message never puts LIVE out, the labels' never stops the rings)
  function viz(m) {
    var root = document.getElementById("viz");
    texts(root, m);
    var s = root.querySelector(".state");
    if (s && m.live !== undefined) s.className = "state mono" + (m.live ? " live" : "");
    var r = root.querySelector(".ring"), r2 = root.querySelector(".ring2");
    if (r && m.ring !== undefined) r.style.transform = "scale(" + (Number(m.ring) || 1) + ")";
    if (r2 && m.ring2 !== undefined) r2.style.transform = "scale(" + (Number(m.ring2) || 1) + ")";
  }
  function zones(m) {
    var root = document.getElementById("zones");
    texts(root, m);
    var box = root.querySelector(".rows");
    var rows = (m.rows && m.rows.length) ? m.rows : [];
    root.querySelector(".empty").style.display = rows.length ? "none" : "block";
    while (box.firstChild) box.removeChild(box.firstChild);
    rows.slice(0, 9).forEach(function (z) {
      var row = document.createElement("div");
      row.className = "row" + (z.on ? " on" : "") + (z.mute ? " mute" : "") + (z.here ? " here" : "");
      var dot = document.createElement("div"); dot.className = "dot"; row.appendChild(dot);
      var who = document.createElement("div"); who.className = "who";
      var n = document.createElement("span"); n.className = "name"; n.textContent = String(z.name || ""); who.appendChild(n);
      var w = document.createElement("span"); w.className = "what"; w.textContent = String(z.what || ""); who.appendChild(w);
      row.appendChild(who);
      var fx = document.createElement("span"); fx.className = "fx mono"; fx.textContent = String(z.fx || ""); row.appendChild(fx);
      var vol = document.createElement("div"); vol.className = "vol";
      var vf = document.createElement("div"); vf.className = "vfill";
      vf.style.width = Math.max(0, Math.min(100, Number(z.vol) || 0)) + "%";
      vol.appendChild(vf); row.appendChild(vol);
      box.appendChild(row);
    });
  }

  show(kind);
  if (O && O.on) {
    O.on("dj:kind", function (m) { try { if (m && /^(now|viz|zones)$/.test(m.kind)) show(m.kind); } catch (e) { emit("dj:log", { text: "kind: " + msg(e) }); } });
    O.on("dj:now", function (m) { try { now(m || {}); } catch (e) { emit("dj:log", { text: "now: " + msg(e) }); } });
    O.on("dj:viz", function (m) { try { viz(m || {}); } catch (e) { emit("dj:log", { text: "viz: " + msg(e) }); } });
    O.on("dj:bars", function (m) {
      try {
        var root = document.getElementById(kind);
        if (root && m) { bars(root, "bars", m.bars); bars(root, "refl", m.refl); }
      } catch (e) { emit("dj:log", { text: "bars: " + msg(e) }); }
    });
    O.on("dj:zones", function (m) { try { zones(m || {}); } catch (e) { emit("dj:log", { text: "zones: " + msg(e) }); } });
  }
  if (O && O.ready) { try { O.ready(); } catch (e) { /* older bridge */ } }
  emit("dj:hello", { ua: String(navigator.userAgent || "").slice(0, 80), kind: kind });
})();
