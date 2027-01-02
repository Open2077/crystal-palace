/* The slot machines' symbols (r36; r45: painted on real reels -- generator/models/m_reels.py): our own drawings, one function a symbol,
 * 100 x 100. Used only by render.js beside it, which turns them into the pictures under generator/models/reels/out. */
(function () {
  "use strict";
  // ------------------------------------------------------------------ the symbols (SVG, 100 x 100)
  function grad(id, a, b) {
    return '<defs><linearGradient id="' + id + '" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="' + a +
      '"/><stop offset="1" stop-color="' + b + '"/></linearGradient></defs>';
  }
  function txt(t, size, fill, stroke, y, ls) {
    return '<text x="50" y="' + (y || 50) + '" text-anchor="middle" dominant-baseline="central" font-family="Archivo Black, DejaVu Sans, Arial" ' +
      'font-weight="900" font-size="' + size + '" fill="' + fill + '" stroke="' + (stroke || "none") + '" stroke-width="' +
      (stroke ? 3 : 0) + '" paint-order="stroke"' + (ls ? ' letter-spacing="' + ls + '"' : "") + ">" + t + "</text>";
  }
  function letter(t, a, b, id) { return grad(id, a, b) + '<rect x="14" y="14" width="72" height="72" rx="14" fill="rgba(255,255,255,0.06)" stroke="url(#' + id + ')" stroke-width="3"/>' + txt(t, t.length > 1 ? 40 : 52, "url(#" + id + ")", "#120a1e"); }
  function bars(k, id) {
    var out = grad(id, "#fff6d0", "#d8a028");
    var h = 15, gap = 6, top = 50 - (k * h + (k - 1) * gap) / 2;
    for (var i = 0; i < k; i++) out += '<rect x="16" y="' + (top + i * (h + gap)) + '" width="68" height="' + h + '" rx="3" fill="#1a1020" stroke="url(#' + id + ')" stroke-width="3"/>' +
      '<text x="50" y="' + (top + i * (h + gap) + h / 2 + 0.5) + '" text-anchor="middle" dominant-baseline="central" font-family="Archivo Black, DejaVu Sans, Arial" font-weight="900" font-size="12" fill="url(#' + id + ')" letter-spacing="2">BAR</text>';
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
        '<path d="M16 36 L84 36 M50 8 L36 36 L50 92 L64 36 Z" fill="none" stroke="rgba(11,53,80,0.55)" stroke-width="2"/>' + txt("WILD", 14, "#08263a", null, 46, 0.5);
    },
    // CRYSTAL FORTUNE
    SC: function (u) {
      return grad(u, "#fff7b0", "#f0a400") + '<path d="M50 6 L61 37 L94 38 L68 58 L77 91 L50 72 L23 91 L32 58 L6 38 L39 37 Z" fill="url(#' + u + ')" stroke="#5a3a00" stroke-width="3"/>' +
        txt("FREE", 11, "#5a3a00", null, 54, 0.5);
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
        txt("WILD", 23, "#ff8aff", "#4a0a6a", 50, 1);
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
  window.CPSymbols = { icon: ICON, names: Object.keys(ICON) };
})();
