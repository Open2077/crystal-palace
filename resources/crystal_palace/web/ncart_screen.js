/* r34: NCART's board / car screen as a web page (web/ncart_screen.html). client/ncart_fx.lua sends
 *   ncart:board { line, color, clock, station, next, now, state, closing, away, after, pct, foot }
 *   ncart:car   { line, color, clock, label, next, eta, pct, route }
 * every half second; the page shows the layout of the last one and answers ncart:hello { ua } once it runs (then the game
 * sends it the last model again) and ncart:log on a failure. */
(function () {
  "use strict";
  var O = window.Open77;
  function emit(ev, payload) { try { if (O && O.emit) O.emit(ev, payload || {}); } catch (e) { /* no bridge */ } }
  function msg(e) { return String(e && e.message ? e.message : e); }
  var COLOR = /^#[0-9a-fA-F]{3,8}$/;

  function show(kind, m) {
    var root = document.getElementById(kind);
    if (!root || !m || typeof m !== "object") return;
    ["board", "car"].forEach(function (k) {
      var el = document.getElementById(k);
      if (el) el.className = "layout" + (k === kind ? " on" : "");
    });
    var color = (typeof m.color === "string" && COLOR.test(m.color)) ? m.color : "#e8b04a";
    var nodes = root.querySelectorAll("[data-k]");
    for (var i = 0; i < nodes.length; i++) {
      var el = nodes[i], k = el.getAttribute("data-k");
      if (k === "color-bg") { el.style.background = color; continue; }
      if (k === "pct") {
        var p = Math.max(0, Math.min(100, Number(m.pct) || 0));
        el.style.width = p + "%";
        el.style.background = color;
        continue;
      }
      if (m[k] === undefined || m[k] === null) continue;
      var text = String(m[k]);
      if (el.textContent !== text) el.textContent = text;
    }
    if (kind === "board") {
      var next = root.querySelector(".next"), state = root.querySelector(".state");
      if (next) next.className = "next" + (m.now ? " now" : "");
      if (state) state.className = "state" + (m.closing ? " closing" : (m.away ? " away" : ""));
    }
  }

  if (O && O.on) {
    O.on("ncart:board", function (m) { try { show("board", m); } catch (e) { emit("ncart:log", { text: "board: " + msg(e) }); } });
    O.on("ncart:car", function (m) { try { show("car", m); } catch (e) { emit("ncart:log", { text: "car: " + msg(e) }); } });
  }
  if (O && O.ready) { try { O.ready(); } catch (e) { /* older bridge */ } }
  emit("ncart:hello", { ua: String(navigator.userAgent || "").slice(0, 80) });
})();
