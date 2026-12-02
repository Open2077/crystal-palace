/* Crystal Palace Casino: the SLOT MACHINES on the machine's screen (r36). Four games (shared/slots.lua): NEON SEVENS,
 * CRYSTAL FORTUNE, COMBAT ZONE, NIGHT CITY JACKPOT. The server stops the reels and pays (server/slots.lua); this page
 * only ASKS ("bet", "spin") and shows: the reels turn on their real strips and land where the server stopped them, the
 * winning lines light up, the win counts up, the free spins play themselves, the jackpot gets its moment.
 * Keys: Space / Enter spin, Up / Down (or + / -) the stake, A auto-spin, P the paytable. */
(function () {
  "use strict";
  var CELL_W = 148, CELL_H = 120, GAP = 10;
  var Z = {
    built: null, el: null, theme: null, v: null, lastId: null, anim: null, auto: false, autoLeft: 0, payOpen: false,
    api: null, shownChips: null, pendingChips: null, freeTimer: null, autoTimer: null, waitingSpin: false, lastAsk: 0
  };

  function fmt(n) { n = Math.floor(n || 0); return (n < 0 ? "-" : "") + Math.abs(n).toString().replace(/\B(?=(\d{3})+(?!\d))/g, ","); }
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function arr(x) {
    if (Array.isArray(x)) return x;
    if (x && typeof x === "object") {
      var ks = Object.keys(x);
      if (!ks.length) return [];
      if (ks.every(function (k) { return /^\d+$/.test(k); })) return ks.sort(function (a, b) { return a - b; }).map(function (k) { return x[k]; });
    }
    return x == null ? [] : x;
  }

  // ------------------------------------------------------------------ the symbols (SVG, 100 x 100)
  function grad(id, a, b) {
    return '<defs><linearGradient id="' + id + '" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="' + a +
      '"/><stop offset="1" stop-color="' + b + '"/></linearGradient></defs>';
  }
  function txt(t, size, fill, stroke, y, ls) {
    return '<text x="50" y="' + (y || 50) + '" text-anchor="middle" dominant-baseline="central" font-family="Bahnschrift, Segoe UI, Arial" ' +
      'font-weight="900" font-size="' + size + '" fill="' + fill + '" stroke="' + (stroke || "none") + '" stroke-width="' +
      (stroke ? 3 : 0) + '" paint-order="stroke"' + (ls ? ' letter-spacing="' + ls + '"' : "") + ">" + t + "</text>";
  }
  function letter(t, a, b, id) { return grad(id, a, b) + '<rect x="14" y="14" width="72" height="72" rx="14" fill="rgba(255,255,255,0.06)" stroke="url(#' + id + ')" stroke-width="3"/>' + txt(t, t.length > 1 ? 40 : 52, "url(#" + id + ")", "#120a1e"); }
  function bars(k, id) {
    var out = grad(id, "#fff6d0", "#d8a028");
    var h = 15, gap = 6, top = 50 - (k * h + (k - 1) * gap) / 2;
    for (var i = 0; i < k; i++) out += '<rect x="16" y="' + (top + i * (h + gap)) + '" width="68" height="' + h + '" rx="3" fill="#1a1020" stroke="url(#' + id + ')" stroke-width="3"/>' +
      '<text x="50" y="' + (top + i * (h + gap) + h / 2 + 0.5) + '" text-anchor="middle" dominant-baseline="central" font-family="Bahnschrift, Segoe UI, Arial" font-weight="900" font-size="12" fill="url(#' + id + ')" letter-spacing="2">BAR</text>';
    return out;
  }
  var ICON = {
    // NEON SEVENS
    S7: function (u) { return grad(u, "#ff8aa8", "#d0103a") + txt("7", 86, "url(#" + u + ")", "#3a0010", 52); },
    B3: function (u) { return bars(3, u); },
    B2: function (u) { return bars(2, u); },
    BR: function (u) { return bars(1, u); },
    CH: function (u) {
      return grad(u, "#ff6b6b", "#a8001c") + '<path d="M50 18 C 46 34, 38 44, 32 58 M50 18 C 56 36, 62 46, 68 60" stroke="#3fa34d" stroke-width="5" fill="none"/>' +
        '<path d="M50 18 q 14 -6 22 4 q -12 6 -22 -4z" fill="#4cc25a"/>' +
        '<circle cx="32" cy="66" r="16" fill="url(#' + u + ')"/><circle cx="68" cy="68" r="16" fill="url(#' + u + ')"/>' +
        '<circle cx="27" cy="60" r="4" fill="rgba(255,255,255,0.6)"/><circle cx="63" cy="62" r="4" fill="rgba(255,255,255,0.6)"/>';
    },
    XX: function () { return ""; },
    WD: function (u) {
      return grad(u, "#e9fbff", "#38b6ff") + '<path d="M50 8 L84 36 L50 92 L16 36 Z" fill="url(#' + u + ')" stroke="#0b3550" stroke-width="3"/>' +
        '<path d="M16 36 L84 36 M50 8 L36 36 L50 92 L64 36 Z" fill="none" stroke="rgba(11,53,80,0.55)" stroke-width="2"/>' + txt("WILD", 17, "#08263a", null, 47, 1);
    },
    // CRYSTAL FORTUNE
    SC: function (u) {
      return grad(u, "#fff7b0", "#f0a400") + '<path d="M50 6 L61 37 L94 38 L68 58 L77 91 L50 72 L23 91 L32 58 L6 38 L39 37 Z" fill="url(#' + u + ')" stroke="#5a3a00" stroke-width="3"/>' +
        txt("FREE", 13, "#5a3a00", null, 55, 1);
    },
    PL: function (u) {
      return grad(u, "#d8f6ff", "#4aa8d8") + '<path d="M18 86 V50 h10 v-8 h8 v8 h8 V30 l6 -14 l6 14 V58 h8 v-8 h8 v8 h10 V86 Z" fill="url(#' + u + ')" stroke="#0e2a40" stroke-width="3"/>' +
        '<rect x="44" y="62" width="12" height="24" rx="6" fill="#0e2a40"/>';
    },
    CR: function (u) {
      return grad(u, "#fff2a8", "#d39a00") + '<path d="M14 72 L18 30 L36 50 L50 22 L64 50 L82 30 L86 72 Z" fill="url(#' + u + ')" stroke="#4a3000" stroke-width="3"/>' +
        '<rect x="14" y="72" width="72" height="12" rx="3" fill="url(#' + u + ')" stroke="#4a3000" stroke-width="3"/><circle cx="50" cy="56" r="6" fill="#d0103a"/>';
    },
    DM: function (u) {
      return grad(u, "#ffd6f6", "#c2309e") + '<path d="M28 20 H72 L90 42 L50 88 L10 42 Z" fill="url(#' + u + ')" stroke="#3a0630" stroke-width="3"/>' +
        '<path d="M10 42 H90 M28 20 L38 42 L50 88 L62 42 L72 20 M38 42 L50 20 L62 42" fill="none" stroke="rgba(58,6,48,0.5)" stroke-width="2"/>';
    },
    AC: function (u) { return letter("A", "#ffe39a", "#e08a00", u); },
    KG: function (u) { return letter("K", "#b9f3ff", "#2a9ed8", u); },
    QN: function (u) { return letter("Q", "#ffc0e0", "#d8307e", u); },
    JK: function (u) { return letter("J", "#c8ffbf", "#38b04a", u); },
    TN: function (u) { return letter("10", "#e0d0ff", "#7a52e0", u); },
    // COMBAT ZONE
    SK: function (u) {
      return grad(u, "#ffffff", "#bfc6cf") + '<path d="M50 12 C 26 12, 16 30, 18 48 C 19 58, 26 62, 28 68 L28 80 H72 L72 68 C 74 62, 81 58, 82 48 C 84 30, 74 12, 50 12 Z" fill="url(#' + u + ')" stroke="#1a1a1a" stroke-width="3"/>' +
        '<ellipse cx="37" cy="46" rx="9" ry="10" fill="#111"/><ellipse cx="63" cy="46" rx="9" ry="10" fill="#111"/><path d="M50 56 l-6 10 h12 z" fill="#111"/>' +
        '<path d="M36 80 v8 M44 80 v8 M52 80 v8 M60 80 v8" stroke="#1a1a1a" stroke-width="3"/>' + txt("WILD", 12, "#ff3d3d", "#000", 94, 1);
    },
    GR: function (u) {
      return grad(u, "#9ad46a", "#3a6a1e") + '<rect x="40" y="10" width="20" height="12" rx="2" fill="#7c8a90" stroke="#222" stroke-width="2"/>' +
        '<path d="M60 16 q 18 -2 18 16" stroke="#7c8a90" stroke-width="5" fill="none"/><circle cx="78" cy="34" r="6" fill="none" stroke="#c0c8cc" stroke-width="3"/>' +
        '<ellipse cx="50" cy="56" rx="26" ry="32" fill="url(#' + u + ')" stroke="#1c3010" stroke-width="3"/>' +
        '<path d="M26 48 H74 M26 64 H74 M38 26 V86 M50 24 V88 M62 26 V86" stroke="rgba(20,40,10,0.45)" stroke-width="2"/>';
    },
    BD: function (u) {
      return grad(u, "#ffe9a0", "#c58a10") + '<path d="M50 8 L84 22 V48 C 84 70, 66 84, 50 92 C 34 84, 16 70, 16 48 V22 Z" fill="url(#' + u + ')" stroke="#3a2600" stroke-width="3"/>' +
        txt("MAX", 18, "#3a2600", null, 44, 1) + txt("TAC", 18, "#3a2600", null, 64, 1);
    },
    CM: function (u) {
      return grad(u, "#f2f6fa", "#7a8a9a") + '<path d="M20 86 L30 54 L42 50 L44 26 Q 46 18 52 26 L52 46 L56 20 Q 60 12 64 20 L62 46 L68 26 Q 72 20 76 28 L72 52 L80 44 Q 88 42 84 52 L70 74 L64 86 Z" fill="url(#' + u + ')" stroke="#20303c" stroke-width="3"/>' +
        '<path d="M30 70 h30 M34 62 h26" stroke="#00e5ff" stroke-width="3"/>';
    },
    RF: function (u) {
      return grad(u, "#b8c4cc", "#4a5660") + '<path d="M6 46 H62 L66 40 H90 V50 H70 L66 56 H44 L38 74 H26 L30 56 H14 L6 60 Z" fill="url(#' + u + ')" stroke="#141a1e" stroke-width="3"/>' +
        '<rect x="40" y="36" width="16" height="6" fill="#141a1e"/>';
    },
    PS: function (u) {
      return grad(u, "#d4dce2", "#5c6a74") + '<path d="M14 34 H82 V48 H54 L50 54 H44 L40 82 H24 L30 54 V48 H14 Z" fill="url(#' + u + ')" stroke="#141a1e" stroke-width="3"/>' +
        '<path d="M44 54 q 4 10 12 6" stroke="#141a1e" stroke-width="3" fill="none"/>';
    },
    KN: function (u) {
      return grad(u, "#ffffff", "#9aa8b2") + '<path d="M16 84 L60 40 Q 78 20 90 10 Q 82 30 66 46 L24 88 Z" fill="url(#' + u + ')" stroke="#1a1e22" stroke-width="3"/>' +
        '<path d="M10 74 L26 90" stroke="#5a3a1a" stroke-width="10" stroke-linecap="round"/>';
    },
    AM: function (u) {
      var o = grad(u, "#ffe8a0", "#b07a10");
      [28, 50, 72].forEach(function (x) {
        o += '<path d="M' + (x - 8) + ' 84 V44 Q ' + x + ' 18 ' + (x + 8) + ' 44 V84 Z" fill="url(#' + u + ')" stroke="#3a2400" stroke-width="3"/>' +
          '<rect x="' + (x - 9) + '" y="76" width="18" height="8" fill="#8a5a10"/>';
      });
      return o;
    },
    // NIGHT CITY JACKPOT
    NE: function (u) {
      return grad(u, "#ffb0ff", "#a020f0") + '<rect x="8" y="26" width="84" height="48" rx="10" fill="#14041e" stroke="url(#' + u + ')" stroke-width="4"/>' +
        txt("WILD", 26, "#ff8aff", "#4a0a6a", 50, 2);
    },
    JP: function (u) {
      return grad(u, "#fff6b0", "#e0a000") + '<circle cx="50" cy="50" r="40" fill="url(#' + u + ')" stroke="#4a3000" stroke-width="4"/>' +
        '<circle cx="50" cy="50" r="31" fill="none" stroke="rgba(74,48,0,0.6)" stroke-width="2" stroke-dasharray="4 4"/>' + txt("JACK", 17, "#4a3000", null, 42, 1) + txt("POT", 17, "#4a3000", null, 60, 1);
    },
    GD: function (u) {
      return grad(u, "#fff3b0", "#c89200") + '<path d="M10 76 L20 56 H48 L54 76 Z M46 76 L56 56 H84 L90 76 Z M28 54 L38 34 H66 L72 54 Z" fill="url(#' + u + ')" stroke="#4a3400" stroke-width="3"/>';
    },
    HS: function (u) {
      return grad(u, "#e8eef2", "#7c8892") + '<path d="M22 84 V48 A28 28 0 0 1 78 48 V84 H62 V48 A12 12 0 0 0 38 48 V84 Z" fill="url(#' + u + ')" stroke="#1e2428" stroke-width="3"/>' +
        '<circle cx="30" cy="70" r="3" fill="#1e2428"/><circle cx="70" cy="70" r="3" fill="#1e2428"/><circle cx="26" cy="54" r="3" fill="#1e2428"/><circle cx="74" cy="54" r="3" fill="#1e2428"/>';
    },
    BL: function (u) {
      return grad(u, "#fff2a0", "#d09000") + '<path d="M50 12 C 30 12, 26 34, 26 50 C 26 62, 18 70, 14 76 H86 C 82 70, 74 62, 74 50 C 74 34, 70 12, 50 12 Z" fill="url(#' + u + ')" stroke="#4a3200" stroke-width="3"/>' +
        '<circle cx="50" cy="84" r="8" fill="url(#' + u + ')" stroke="#4a3200" stroke-width="3"/><rect x="46" y="6" width="8" height="8" rx="2" fill="#4a3200"/>';
    },
    DC: function (u) {
      return grad(u, "#ffffff", "#d8dde2") + '<rect x="16" y="16" width="68" height="68" rx="12" fill="url(#' + u + ')" stroke="#20262a" stroke-width="3"/>' +
        '<circle cx="34" cy="34" r="7" fill="#d0103a"/><circle cx="66" cy="34" r="7" fill="#20262a"/><circle cx="50" cy="50" r="7" fill="#20262a"/><circle cx="34" cy="66" r="7" fill="#20262a"/><circle cx="66" cy="66" r="7" fill="#d0103a"/>';
    },
    CN: function (u) {
      return grad(u, "#9af0c8", "#0a9a5a") + '<circle cx="50" cy="50" r="38" fill="url(#' + u + ')" stroke="#04301c" stroke-width="4"/>' +
        '<circle cx="50" cy="50" r="38" fill="none" stroke="#ffffff" stroke-width="8" stroke-dasharray="10 14"/><circle cx="50" cy="50" r="22" fill="#063a22"/>' + txt("CP", 18, "#9af0c8", null, 51, 1);
    }
  };
  // one drawing per symbol, made once (its gradient's id is the symbol's: every copy draws the same)
  var drawn = {};
  function svg(sym) {
    if (!drawn[sym]) {
      var f = ICON[sym];
      var inner = f ? f("slg_" + sym) : txt(esc(sym), 30, "#fff");
      drawn[sym] = '<svg class="sym" viewBox="0 0 100 100" width="96" height="96">' + inner + "</svg>";
    }
    return drawn[sym];
  }

  // ------------------------------------------------------------------ the page's own style (once)
  function style() {
    if (document.getElementById("slots-style")) return;
    var css = [
      "body.game-slots #rack, body.game-slots #players { display: none !important; }",
      "body.game-slots #game { left: 50%; transform: translateX(-50%); bottom: 26px; width: 980px; padding: 14px 18px 14px; }",
      ".sl-head { display: flex; align-items: baseline; gap: 18px; margin-bottom: 8px; }",
      ".sl-name { font-size: 30px; font-weight: 900; letter-spacing: 0.12em; }",
      ".sl-tag { font-size: 15px; color: var(--muted); flex: 1; }",
      ".sl-jp { font-size: 18px; font-weight: 800; color: #ffe066; letter-spacing: 0.06em; }",
      ".sl-jp b { font-size: 26px; }",
      ".sl-window { position: relative; margin: 0 auto; border-radius: 12px; padding: 10px; background: linear-gradient(180deg, #05060c, #10121e); box-shadow: inset 0 0 30px rgba(0,0,0,0.9); }",
      ".sl-reels { position: relative; display: flex; gap: " + GAP + "px; }",
      ".sl-reel { position: relative; width: " + CELL_W + "px; height: " + (CELL_H * 3) + "px; overflow: hidden; border-radius: 8px; background: linear-gradient(180deg, #1b1d2c, #2a2d44 50%, #1b1d2c); box-shadow: inset 0 12px 18px rgba(0,0,0,0.7), inset 0 -12px 18px rgba(0,0,0,0.7); }",
      ".sl-strip { position: absolute; left: 0; top: 0; width: 100%; will-change: transform; }",
      ".sl-cell { width: " + CELL_W + "px; height: " + CELL_H + "px; display: flex; align-items: center; justify-content: center; }",
      ".sl-cell .sym { filter: drop-shadow(0 3px 4px rgba(0,0,0,0.6)); }",
      ".sl-cell.win { animation: slpulse 0.9s ease-in-out infinite; }",
      "@keyframes slpulse { 0%,100% { transform: scale(1); filter: brightness(1); } 50% { transform: scale(1.08); filter: brightness(1.45); } }",
      ".sl-lines { position: absolute; left: 10px; top: 10px; pointer-events: none; }",
      ".sl-info { display: flex; align-items: center; justify-content: space-between; margin: 10px 4px 8px; font-size: 18px; min-height: 30px; }",
      ".sl-win { font-size: 28px; font-weight: 900; color: var(--gold-2); }",
      ".sl-msg { color: var(--muted); }",
      ".sl-free { font-weight: 900; color: #8affc1; letter-spacing: 0.06em; }",
      ".sl-ctrl { display: flex; align-items: center; gap: 12px; }",
      ".sl-bet { display: flex; align-items: center; gap: 8px; padding: 6px 10px; border: 1px solid var(--line); border-radius: 10px; }",
      ".sl-bet .v { min-width: 110px; text-align: center; font-size: 24px; font-weight: 900; color: var(--gold-2); }",
      ".sl-bet .l { font-size: 12px; letter-spacing: 0.18em; color: var(--muted); }",
      ".sl-spin { flex: 1; font-size: 26px !important; font-weight: 900 !important; padding: 12px 0 !important; letter-spacing: 0.1em; }",
      ".sl-pay { position: absolute; left: 10px; right: 10px; top: 10px; bottom: 10px; background: rgba(6,8,14,0.96); border-radius: 10px; padding: 12px 16px; overflow: auto; font-size: 16px; z-index: 3; }",
      ".sl-pay table { width: 100%; border-collapse: collapse; }",
      ".sl-pay td { padding: 2px 6px; border-bottom: 1px solid rgba(255,255,255,0.06); }",
      ".sl-pay .sym { width: 40px; height: 40px; vertical-align: middle; }",
      ".sl-pay .note { color: var(--muted); margin-top: 8px; font-size: 14px; }",
      ".sl-big { position: absolute; left: 0; right: 0; top: 50%; transform: translateY(-50%); text-align: center; z-index: 2; pointer-events: none; font-weight: 900; text-shadow: 0 4px 16px #000, 0 0 30px rgba(255,220,100,0.6); }",
      ".sl-big .a { font-size: 64px; color: #ffe066; letter-spacing: 0.08em; }",
      ".sl-big .b { font-size: 34px; color: #fff; }",
      ".btn.on { box-shadow: 0 0 0 2px #8affc1 inset; color: #8affc1; }"
    ].join("\n");
    var st = document.createElement("style");
    st.id = "slots-style";
    st.textContent = css;
    document.head.appendChild(st);
  }

  // ------------------------------------------------------------------ building the machine
  function strips(T) { return arr(T.strips).map(arr); }
  function lines(T) { return arr(T.lines).map(arr); }
  function cellsFor(strip, top, rows) {
    var out = [];
    for (var k = 0; k < rows; k++) out.push(strip[((top - 1 + k) % strip.length + strip.length) % strip.length]);
    return out;
  }
  function build(v) {
    var T = v.slots.theme;
    style();
    var game = document.getElementById("game");
    var W = T.reels * CELL_W + (T.reels - 1) * GAP;
    var h = '<div class="sl-head"><span class="sl-name" style="color:' + esc(T.color) + '">' + esc(T.name) + '</span><span class="sl-tag">' + esc(T.tagline) +
      '</span><span class="sl-jp" id="sl-jp"></span></div>' +
      '<div class="sl-window" style="width:' + W + 'px"><div class="sl-reels" id="sl-reels">';
    var ss = strips(T);
    for (var r = 0; r < T.reels; r++) h += '<div class="sl-reel" style="border-top:3px solid ' + esc(T.color) + '"><div class="sl-strip" id="sl-strip' + r + '"></div></div>';
    h += '</div><svg class="sl-lines" id="sl-lines" width="' + W + '" height="' + (CELL_H * 3) + '"></svg><div class="sl-big" id="sl-big"></div>' +
      '<div class="sl-pay" id="sl-pay" style="display:none"></div></div>' +
      '<div class="sl-info"><span class="sl-msg" id="sl-msg">Choose your stake and spin.</span><span class="sl-free" id="sl-free"></span><span class="sl-win" id="sl-win"></span></div>' +
      '<div class="sl-ctrl"><div class="sl-bet"><button class="btn ghost" id="sl-down"><span class="k">&#8595;</span></button><div><div class="l">STAKE</div><div class="v" id="sl-stake"></div></div>' +
      '<button class="btn ghost" id="sl-up"><span class="k">&#8593;</span></button></div>' +
      '<button class="btn gold sl-spin" id="sl-spin"><span class="k">Space</span> SPIN</button>' +
      '<button class="btn ghost" id="sl-auto"><span class="k">A</span> Auto</button><button class="btn ghost" id="sl-paybtn"><span class="k">P</span> Paytable</button></div>';
    game.innerHTML = h;
    Z.el = game;
    Z.built = T.id;
    Z.theme = T;
    // the reels at rest: the last spin's stops, or each strip's start
    var last = v.slots.last;
    Z.stops = [];
    for (r = 0; r < T.reels; r++) {
      var top = last && arr(last.stops)[r] ? arr(last.stops)[r] : 1 + r * 3;
      Z.stops[r] = top;
      setStrip(r, cellsFor(ss[r], top, T.rows));
    }
    document.getElementById("sl-spin").addEventListener("click", spin);
    document.getElementById("sl-up").addEventListener("click", function () { stake(1); });
    document.getElementById("sl-down").addEventListener("click", function () { stake(-1); });
    document.getElementById("sl-auto").addEventListener("click", toggleAuto);
    document.getElementById("sl-paybtn").addEventListener("click", togglePay);
    payTable(T);
  }
  function setStrip(r, syms, offset) {
    var el = document.getElementById("sl-strip" + r);
    if (!el) return;
    el.style.transition = "none";
    el.style.transform = "translateY(" + (offset || 0) + "px)";
    el.innerHTML = syms.map(function (s) { return '<div class="sl-cell" data-s="' + esc(s) + '">' + svg(s) + "</div>"; }).join("");
  }
  function payTable(T) {
    var rows = arr(T.paytable).map(function (p) {
      var pays = arr(p.pays).map(function (c) { return c.n + "&times; " + fmt(c.mult); }).join(" &nbsp; ");
      return "<tr><td>" + svg(p.sym).replace('width="96" height="96"', 'width="40" height="40"') + "</td><td>" + esc(p.name) + "</td><td>" + pays + "</td></tr>";
    }).join("");
    var notes = ["Line wins pay the line bet (the stake / " + arr(T.lines).length + " lines) times the number shown, from the leftmost reel."];
    var syms = T.symbols || {};
    Object.keys(syms).forEach(function (k) { if (syms[k].wild) notes.push(esc(syms[k].name) + " stands for every symbol but " + (T.scatter ? "the scatter" : "") + (T.jackpot ? "the jackpot" : "") + "."); });
    if (T.scatter) {
      var sp = T.scatter.pays || {}, fr = T.scatter.free || {};
      notes.push(esc((syms[T.scatter.sym] || {}).name) + " pays anywhere: 3 &times; " + (sp[3] || sp["3"]) + ", 4 &times; " + (sp[4] || sp["4"]) + ", 5 &times; " + (sp[5] || sp["5"]) +
        " the stake; three or more: " + (fr[3] || fr["3"]) + " / " + (fr[4] || fr["4"]) + " / " + (fr[5] || fr["5"]) + " free spins, every win in them &times;" + T.scatter.mult + ".");
    }
    if (T.jackpot) notes.push("The jackpot symbol in view on every reel wins the progressive JACKPOT -- every spin on these machines feeds it.");
    if (T.rtp) notes.push("Returns about " + (T.rtp * 100).toFixed(1) + "% of what is staked, in the long run.");
    document.getElementById("sl-pay").innerHTML = "<table>" + rows + "</table>" + notes.map(function (n) { return '<div class="note">' + n + "</div>"; }).join("");
  }
  function togglePay() {
    Z.payOpen = !Z.payOpen;
    var p = document.getElementById("sl-pay");
    if (p) p.style.display = Z.payOpen ? "block" : "none";
  }

  // ------------------------------------------------------------------ asking
  function stake(dir) {
    var v = Z.v;
    if (!v || Z.anim) return;
    var bets = arr(v.slots.bets), cur = v.slots.bet, i = bets.indexOf(cur);
    var next = bets[Math.max(0, Math.min(bets.length - 1, (i < 0 ? 0 : i) + dir))];
    if (next !== cur) { Z.api.act("bet", { amount: next }); v.slots.bet = next; showStake(v); }
  }
  function spin() {
    var v = Z.v;
    if (!v || Z.anim || Z.waitingSpin) return;
    if (v.slots.busyMs > 0 && Date.now() - Z.lastAsk < v.slots.busyMs) return;
    var free = v.slots.free && v.slots.free.left > 0;
    if (!free && (v.you.chips || 0) < v.slots.bet) {
      Z.api.toast("Not enough chips for this stake -- the cashier tops you up once a day.", "error");
      stopAuto("no chips");
      return;
    }
    Z.waitingSpin = true;
    Z.lastAsk = Date.now();
    Z.api.act("spin", {});
    setTimeout(function () { Z.waitingSpin = false; }, 1500);      // a refused ask frees the button again
  }
  function toggleAuto() {
    Z.auto = !Z.auto;
    Z.autoLeft = Z.auto ? 50 : 0;
    var b = document.getElementById("sl-auto");
    if (b) b.className = "btn ghost" + (Z.auto ? " on" : "");
    if (Z.auto && !Z.anim) spin();
  }
  function stopAuto(why) {
    if (!Z.auto) return;
    Z.auto = false;
    Z.autoLeft = 0;
    var b = document.getElementById("sl-auto");
    if (b) b.className = "btn ghost";
    if (why) Z.api.emit("log", { text: "slots: auto-spin stopped (" + why + ")" });
  }

  // ------------------------------------------------------------------ the spin on screen
  function showStake(v) {
    var el = document.getElementById("sl-stake");
    if (el) el.textContent = fmt(v.slots.bet);
  }
  function showJackpot(v) {
    var el = document.getElementById("sl-jp");
    if (el) el.innerHTML = v.slots.jackpot != null ? "JACKPOT <b>" + fmt(v.slots.jackpot) + "</b>" : "";
  }
  function showFree(v, left) {
    var el = document.getElementById("sl-free");
    if (!el) return;
    var f = v.slots.free;
    var n = left != null ? left : (f ? f.left : 0);
    el.textContent = n > 0 ? "FREE SPINS: " + n + " LEFT  x" + (f ? f.mult : (Z.theme.scatter ? Z.theme.scatter.mult : 1)) : "";
  }
  function clearWins() {
    var l = document.getElementById("sl-lines");
    if (l) l.innerHTML = "";
    var cells = Z.el ? Z.el.querySelectorAll(".sl-cell.win") : [];
    for (var i = 0; i < cells.length; i++) cells[i].classList.remove("win");
    var big = document.getElementById("sl-big");
    if (big) big.innerHTML = "";
  }
  function cellAt(r, row) {
    var st = document.getElementById("sl-strip" + r);
    return st ? st.children[row - 1] : null;
  }
  var LINE_COLORS = ["#ffe066", "#6fd6ff", "#ff6b9e", "#8affc1", "#ff9a3d", "#c08aff", "#ffffff"];
  function showWins(last) {
    var T = Z.theme, L = lines(T), svgEl = document.getElementById("sl-lines");
    var parts = "";
    arr(last.wins).forEach(function (w, i) {
      if (w.jackpot) return;
      var line = L[w.line - 1];
      if (!line) return;
      var pts = [];
      for (var r = 0; r < T.reels; r++) {
        pts.push((r * (CELL_W + GAP) + CELL_W / 2) + "," + ((line[r] - 1) * CELL_H + CELL_H / 2));
        if (r < w.n) { var c = cellAt(r, line[r]); if (c) c.classList.add("win"); }
      }
      parts += '<polyline points="' + pts.join(" ") + '" fill="none" stroke="' + LINE_COLORS[i % LINE_COLORS.length] + '" stroke-width="5" stroke-linejoin="round" stroke-opacity="0.85"/>';
    });
    var sc = last.scatter;
    if (sc && sc.n >= 3) arr(sc.at).forEach(function (p) { p = arr(p); var c = cellAt(p[0] - 1, p[1]); if (c) c.classList.add("win"); });
    if (last.jackpotAt) arr(last.jackpotAt).forEach(function (p) { p = arr(p); var c = cellAt(p[0] - 1, p[1]); if (c) c.classList.add("win"); });
    if (svgEl) svgEl.innerHTML = parts;
  }
  function countUp(el, to, ms) {
    var t0 = Date.now();
    (function step() {
      var k = Math.min(1, (Date.now() - t0) / ms);
      el.textContent = "WIN " + fmt(Math.floor(to * (1 - Math.pow(1 - k, 3))));
      if (k < 1) setTimeout(step, 30);
    })();
  }
  function animate(v) {
    var T = Z.theme, last = v.slots.last, ss = strips(T), stops = arr(last.stops);
    clearWins();
    var spinMs = (last.feature || last.jackpot) ? (v.slots.featureMs || 4200) : (v.slots.spinMs || 2400);
    var msg = document.getElementById("sl-msg"), win = document.getElementById("sl-win");
    if (msg) msg.textContent = last.free ? "Free spin..." : "Good luck...";
    if (win) win.textContent = "";
    Z.anim = { id: last.id, until: Date.now() + spinMs };
    var reelMs = function (r) { return Math.floor(spinMs * (0.45 + 0.5 * r / Math.max(1, T.reels - 1)) - 120); };
    for (var r = 0; r < T.reels; r++) {
      var strip = ss[r], n = strip.length;
      // the reel turns down, as a real one: the strip read on from the stop, the view starting where it rests now
      // (`turns` symbols on: the way back to the stop, and once or twice round more for the later reels)
      var from = (Z.stops && Z.stops[r]) || stops[r];
      var turns = (((from - stops[r]) % n) + n) % n + n * (r < 2 ? 1 : 2);
      var syms = [];
      for (var k = 0; k < turns + T.rows; k++) syms.push(strip[(((stops[r] - 1 + k) % n) + n) % n]);
      setStrip(r, syms, -turns * CELL_H);
      var el = document.getElementById("sl-strip" + r);
      void el.offsetHeight;
      var ms = reelMs(r);
      el.style.transition = "transform " + ms + "ms cubic-bezier(0.16, 0.84, 0.32, 1.06)";
      el.style.transform = "translateY(0px)";
      (function (rr, at) { setTimeout(function () { Z.api.sfx("tick"); if (rr === T.reels - 1) settled(v); }, at); })(r, ms);
    }
    Z.api.sfx("click");
  }
  function settled(v) {
    var T = Z.theme, last = v.slots.last;
    // the reels at rest: exactly the server's three rows (no leftover strip above them)
    var ss = strips(T), stops = arr(last.stops);
    for (var r = 0; r < T.reels; r++) setStrip(r, cellsFor(ss[r], stops[r], T.rows));
    Z.stops = stops.slice();
    Z.anim = null;
    showWins(last);
    var msg = document.getElementById("sl-msg"), win = document.getElementById("sl-win"), big = document.getElementById("sl-big");
    if (Z.pendingChips != null) { Z.api.wallet(Z.pendingChips); Z.pendingChips = null; }
    var bigWin = last.win >= last.bet * 20;
    if (last.jackpot) {
      big.innerHTML = '<div class="a">JACKPOT!</div><div class="b">' + fmt(last.jackpot) + " chips</div>";
      Z.api.banner("JACKPOT!", "+" + fmt(last.win), "");
      stopAuto("jackpot");
    } else if (last.feature) {
      big.innerHTML = '<div class="a">FREE SPINS</div><div class="b">' + last.feature + " spins, wins x" + (T.scatter ? T.scatter.mult : 1) + "</div>";
      Z.api.sfx("win");
    } else if (bigWin) {
      big.innerHTML = '<div class="a">BIG WIN</div><div class="b">' + fmt(last.win) + "</div>";
      Z.api.sfx("win");
    }
    if (last.win > 0) {
      countUp(win, last.win, bigWin ? 1600 : 700);
      if (!bigWin && !last.jackpot && !last.feature) Z.api.sfx("win");
      var lw = arr(last.wins).filter(function (w) { return !w.jackpot; });
      msg.textContent = lw.length ? lw.length + " winning line" + (lw.length > 1 ? "s" : "") + (last.mult > 1 ? " x" + last.mult : "") : (last.scatter && last.scatter.n >= 3 ? last.scatter.n + " scatters" : "");
    } else {
      win.textContent = "";
      msg.textContent = last.free ? "Free spin -- no win." : "No win -- spin again.";
    }
    if (last.freeDone) Z.api.banner("Free spins over", "+" + fmt(last.freeDone.won) + " in " + last.freeDone.played + " spins", "");
    showFree(Z.v, last.freeLeft);
    // free spins play themselves; auto-spin goes on (until a feature, a big win, the jackpot or no chips)
    var freeLeft = (Z.v.slots.free && Z.v.slots.free.left > 0) || last.freeLeft > 0;
    clearTimeout(Z.freeTimer);
    clearTimeout(Z.autoTimer);
    if (freeLeft) {
      Z.freeTimer = setTimeout(function () { if (!Z.anim) spin(); }, last.feature ? 2200 : 900);
    } else if (Z.auto) {
      if (bigWin) stopAuto("big win");
      else {
        Z.autoLeft -= 1;
        if (Z.autoLeft <= 0) stopAuto("50 spins");
        else Z.autoTimer = setTimeout(function () { if (Z.auto && !Z.anim) spin(); }, last.win > 0 ? 1200 : 450);
      }
    }
  }

  // ------------------------------------------------------------------ the state comes in
  function render(v, api) {
    Z.api = api;
    Z.v = v;
    var T = v.slots && v.slots.theme;
    if (!T) { document.getElementById("game").innerHTML = '<div class="muted">This machine is out of order.</div>'; return; }
    if (Z.built !== T.id || !document.getElementById("sl-reels")) { Z.lastId = v.slots.last ? v.slots.last.id : null; build(v); }
    showStake(v);
    showJackpot(v);
    var last = v.slots.last;
    if (last && last.id !== Z.lastId) {
      Z.lastId = last.id;
      Z.waitingSpin = false;
      animate(v);
    } else if (!Z.anim) {
      showFree(v);
    }
  }
  /* the chips shown while the reels turn: the stake taken, the win not yet (it is added when they stop) */
  function walletShown(v) {
    var last = v.slots && v.slots.last;
    if (last && last.id !== Z.lastId && typeof v.you.chips === "number") {
      Z.pendingChips = v.you.chips;
      return v.you.chips - (last.win || 0);
    }
    if (Z.anim && Z.pendingChips != null) return null;
    return v.you.chips;
  }
  function key(k, e) {
    if (k === " " || k === "space" || k === "enter") { e.preventDefault(); spin(); return true; }
    if (k === "arrowup" || k === "up" || k === "+" || k === "=") { e.preventDefault(); stake(1); return true; }
    if (k === "arrowdown" || k === "down" || k === "-") { e.preventDefault(); stake(-1); return true; }
    if (k === "a") { toggleAuto(); return true; }
    if (k === "p") { togglePay(); return true; }
    return false;
  }
  function reset() {
    clearTimeout(Z.freeTimer); clearTimeout(Z.autoTimer);
    Z.built = null; Z.anim = null; Z.auto = false; Z.lastId = null; Z.payOpen = false; Z.pendingChips = null; Z.waitingSpin = false;
  }
  window.CPSlots = { render: render, key: key, reset: reset, walletShown: walletShown, svg: svg, _z: Z,
    help: [["Space / Enter", "spin (free spins play themselves)"], ["Up / Down", "the stake"], ["A", "auto-spin (50 spins; stops on a big win)"], ["P", "the paytable"]] };
})();
