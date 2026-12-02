/* Crystal Palace Casino: the table games' screen. The game (client/main.lua) sends the table's state as the server
 * deals it; every button and key here only ASKS the server (Open77.emit("act", ...)), which checks and answers with the
 * next state. Nothing here decides an outcome. */
(function () {
  "use strict";
  var O = window.Open77;
  var $ = function (id) { return document.getElementById(id); };
  var CHIPS = [1, 5, 25, 100, 500, 1000, 5000];
  var GAME = { blackjack: "Blackjack", baccarat: "Baccarat", roulette: "Roulette", craps: "Craps", poker: "Texas Hold'em", pool: "Pool (8-ball)", slots: "Slots" };
  var REDS = { 1: 1, 3: 1, 5: 1, 7: 1, 9: 1, 12: 1, 14: 1, 16: 1, 18: 1, 19: 1, 21: 1, 23: 1, 25: 1, 27: 1, 30: 1, 32: 1, 34: 1, 36: 1 };
  var S = {
    seated: null, v: null, prev: null, chip: 25, wallet: 0, camera: "seat", sound: true, hint: null, buyin: null,
    timerEnd: 0, timerTotal: 0, cache: {}, raiseTo: null, leaveArmed: 0, helpOpen: false, lastBanner: "", walletShown: null
  };

  function fmt(n) { n = Math.floor(n || 0); return (n < 0 ? "-" : "") + Math.abs(n).toString().replace(/\B(?=(\d{3})+(?!\d))/g, ","); }
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function emit(ev, payload) { try { if (O && O.emit) O.emit(ev, payload || {}); } catch (e) { /* the bridge may not be there in a browser */ } }
  function log(text) { emit("log", { text: text }); }
  // a first chip on an empty spot goes down as at least the table minimum (the server refuses less)
  function betAmount(current, noMin) {
    var lo = S.v && S.v.limits ? S.v.limits[0] : 1;
    if (!noMin && !(current > 0) && S.chip < lo) return lo;
    return S.chip;
  }
  function act(name, args) {
    var a = { act: name };
    if (args) for (var k in args) a[k] = args[k];
    emit("act", a);
    sfx(name === "bet" ? "chip" : "click");
  }
  function setHTML(el, html) {
    if (typeof el === "string") el = $(el);
    if (!el) return;
    if (S.cache[el.id] === html) return;
    S.cache[el.id] = html;
    el.innerHTML = html;
  }
  function card(c, cls) {
    if (!c && cls && cls.indexOf("slot") >= 0) return '<div class="card ' + cls + '"></div>';
    var code = (!c || c === "??") ? "back" : c;
    return '<img class="card ' + (cls || "") + '" src="cards/' + code + '.webp" alt="' + code + '">';
  }
  function chipHTML(v, cls) { return '<div class="chip c' + v + " " + (cls || "") + '" data-v="' + v + '"><span>' + (v >= 1000 ? (v / 1000) + "K" : v) + "</span></div>"; }
  // the game's JSON codec sends an empty Lua table as {}: every list the screen walks is made a list here
  function arr(x) {
    if (Array.isArray(x)) return x;
    if (x && typeof x === "object") {
      var ks = Object.keys(x);
      if (!ks.length) return [];
      if (ks.every(function (k) { return /^\d+$/.test(k); })) return ks.sort(function (a, b) { return a - b; }).map(function (k) { return x[k]; });
    }
    return x == null ? [] : x;
  }
  function norm(v) {
    v.seats = arr(v.seats).map(function (s) {
      if (s.hands !== undefined) { s.hands = arr(s.hands); s.hands.forEach(function (h) { h.cards = arr(h.cards); }); }
      if (s.cards !== undefined) s.cards = arr(s.cards);
      if (v.game === "roulette") s.bets = arr(s.bets);
      if (s.ev !== undefined) s.ev = arr(s.ev);
      return s;
    });
    ["board", "history", "roads", "pots", "limits", "blinds"].forEach(function (k) { if (v[k] !== undefined) v[k] = arr(v[k]); });
    ["dealer", "player", "banker"].forEach(function (k) { if (v[k] && typeof v[k] === "object") v[k].cards = arr(v[k].cards); });
    if (v.game === "craps") v.history = arr(v.history).map(arr);
    arr(v.pots).forEach(function (p) { p.winners = arr(p.winners); });
    if (!v.you) v.you = {};
    return v;
  }
  function me() { var v = S.v; return v && v.you && v.you.seat ? v.seats[v.you.seat - 1] : null; }
  function colorOf(n) { return n === 0 ? "green" : (REDS[n] ? "red" : "black"); }

  // ------------------------------------------------------------------ sound (synthesised, no files)
  var AC = null;
  function sfx(kind) {
    if (!S.sound) return;
    try {
      AC = AC || new (window.AudioContext || window.webkitAudioContext)();
      var t = AC.currentTime;
      var g = AC.createGain();
      g.connect(AC.destination);
      if (kind === "chip" || kind === "card") {
        var len = kind === "chip" ? 0.06 : 0.09;
        var buf = AC.createBuffer(1, Math.floor(AC.sampleRate * len), AC.sampleRate);
        var d = buf.getChannelData(0);
        for (var i = 0; i < d.length; i++) d[i] = (Math.random() * 2 - 1) * Math.pow(1 - i / d.length, kind === "chip" ? 6 : 3);
        var src = AC.createBufferSource();
        src.buffer = buf;
        var f = AC.createBiquadFilter();
        f.type = "bandpass";
        f.frequency.value = kind === "chip" ? 3200 : 1800;
        f.Q.value = kind === "chip" ? 4 : 0.8;
        src.connect(f); f.connect(g);
        g.gain.value = kind === "chip" ? 0.35 : 0.22;
        src.start(t);
      } else {
        var notes = kind === "win" ? [660, 880, 1320] : kind === "lose" ? [330, 247] : kind === "tick" ? [1400] : [900];
        notes.forEach(function (fr, i) {
          var o = AC.createOscillator();
          o.type = kind === "lose" ? "triangle" : "sine";
          o.frequency.value = fr;
          var gg = AC.createGain();
          gg.gain.setValueAtTime(0.0001, t + i * 0.09);
          gg.gain.exponentialRampToValueAtTime(kind === "click" || kind === "tick" ? 0.05 : 0.12, t + i * 0.09 + 0.01);
          gg.gain.exponentialRampToValueAtTime(0.0001, t + i * 0.09 + (kind === "click" || kind === "tick" ? 0.06 : 0.25));
          o.connect(gg); gg.connect(AC.destination);
          o.start(t + i * 0.09); o.stop(t + i * 0.09 + 0.3);
        });
      }
    } catch (e) { /* no audio */ }
  }

  // ------------------------------------------------------------------ toasts, banner, wallet
  function toast(text, kind) {
    var el = document.createElement("div");
    el.className = "toast " + (kind || "");
    el.textContent = text;
    $("toasts").appendChild(el);
    while ($("toasts").children.length > 4) $("toasts").removeChild($("toasts").firstChild);
    setTimeout(function () { if (el.parentNode) el.parentNode.removeChild(el); }, kind === "error" ? 4200 : 3400);
  }
  var bannerTimer = null;
  function banner(big, sub, kind) {
    $("banner-big").textContent = big;
    $("banner-sub").textContent = sub || "";
    var b = $("banner");
    b.className = "banner " + (kind || "");
    void b.offsetWidth;
    clearTimeout(bannerTimer);
    bannerTimer = setTimeout(function () { b.className = "banner hidden"; }, 3000);
    sfx(kind === "lose" ? "lose" : kind === "neutral" ? "click" : "win");
  }
  function wallet(chips) {
    if (typeof chips !== "number") return;
    var old = S.walletShown;
    S.wallet = chips;
    S.walletShown = chips;
    $("w-chips").textContent = fmt(chips);
    $("hint-chips").textContent = fmt(chips);
    if (old != null && old !== chips && S.seated) {
      var d = $("w-delta");
      d.textContent = (chips > old ? "+" : "") + fmt(chips - old);
      d.className = "w-delta " + (chips > old ? "up" : "down");
      clearTimeout(d._t);
      d._t = setTimeout(function () { d.className = "w-delta"; }, 1800);
    }
    renderRack();
  }

  // ------------------------------------------------------------------ the chip rack
  function renderRack() {
    var v = S.v, lo = v && v.limits ? v.limits[0] : 1;
    var html = CHIPS.map(function (c) {
      var off = c > Math.max(S.wallet, 0) || (S.seated && S.seated.game !== "poker" && v && c > v.limits[1]);
      return chipHTML(c, (S.chip === c ? "sel " : "") + (off ? "off" : ""));
    }).join("");
    setHTML("rack-chips", html);
  }
  $("rack-chips").addEventListener("click", function (e) {
    var el = e.target.closest(".chip");
    if (!el) return;
    S.chip = parseInt(el.getAttribute("data-v"), 10);
    sfx("chip");
    renderRack();
  });
  function pickChip(i) { if (CHIPS[i]) { S.chip = CHIPS[i]; sfx("chip"); renderRack(); } }

  // ------------------------------------------------------------------ the prompt
  function showHint(h) {
    S.hint = h;
    var el = $("hint");
    if (!h || !h.show || S.seated) { el.className = "hint hidden"; return; }
    el.className = "hint" + (h.taken ? " taken" : "");
    $("hint-key").textContent = h.key || "E";
    if (h.kind === "cashier") {
      $("hint-title").textContent = "Cashier";
      $("hint-sub").textContent = h.topup ? "Collect today's chips (up to " + fmt(h.daily || 10000) + ")" : "Your casino chips";
    } else if (h.taken) {
      $("hint-title").textContent = (h.title || "") + (h.game === "pool" ? " - taken" : " - seat taken");
      $("hint-sub").textContent = (h.by ? h.by + (h.game === "pool" ? " plays here" : " sits here") : (h.game === "pool" ? "Try the other side" : "Try another seat")) + " - " + (h.room || "");
    } else {
      $("hint-title").textContent = (h.game === "pool" ? "Pick up a cue - " : h.game === "slots" ? "Play - " : "Sit down - ") + (h.title || "");
      $("hint-sub").textContent = (h.room || "") + " - " + (h.limits || "") + (h.tier === "high" ? " - high limit" : "");
    }
    if (typeof h.chips === "number") $("hint-chips").textContent = fmt(h.chips);
  }

  // ------------------------------------------------------------------ the timer
  function setTimer(v) {
    if (v && typeof v.endsIn === "number" && v.total) {
      S.timerEnd = performance.now() + v.endsIn;
      S.timerTotal = v.total;
    } else {
      S.timerEnd = 0;
    }
  }
  var lastTick = -1;
  function frame() {
    var el = $("tb-timer");
    if (S.timerEnd > 0) {
      var left = Math.max(0, S.timerEnd - performance.now());
      var f = S.timerTotal > 0 ? left / S.timerTotal : 0;
      el.style.width = (f * 100).toFixed(2) + "%";
      el.parentNode.className = "tb-timer" + (left < 5000 ? " low" : "");
      var secs = Math.ceil(left / 1000);
      $("tb-timer-txt").textContent = left > 0 ? secs + " s" : "";
      if (left < 5000 && left > 0 && secs !== lastTick && myTurn()) { lastTick = secs; sfx("tick"); }
    } else {
      el.style.width = "0";
      $("tb-timer-txt").textContent = "";
    }
    requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);
  function myTurn() {
    var v = S.v;
    if (!v || !v.you || !v.you.seat) return false;
    if (v.game === "blackjack") return !!(v.you.can || v.you.insurance);
    if (v.game === "poker") return !!v.you.turn;
    if (v.game === "craps") return !!v.you.canRoll;
    if (v.game === "pool") return v.phase === "aim" && !!v.pool && v.pool.turn === v.you.seat;
    return v.phase === "betting";
  }

  // ------------------------------------------------------------------ players
  function playersHTML(v) {
    var rows = v.seats.map(function (s) {
      if (s.empty) return '<div class="p-row empty"><div class="p-head"><span><span class="p-seat">' + s.n + '</span>Empty seat</span></div></div>';
      var cls = "p-row" + (s.me ? " me" : "") + (seatTurn(v, s) ? " turn" : "") + (s.folded ? " folded" : "");
      var info = seatInfo(v, s);
      return '<div class="' + cls + '"><div class="p-head"><span class="p-name"><span class="p-seat">' + s.n + "</span>" + esc(s.name) +
        (s.me ? ' <span class="tag gold">you</span>' : "") + (s.ghost ? ' <span class="tag">left</span>' : "") + "</span>" +
        (typeof s.net === "number" && s.net !== 0 ? '<span class="tag ' + (s.net > 0 ? "win" : "lose") + '">' + (s.net > 0 ? "+" : "") + fmt(s.net) + "</span>" : "") +
        '</div><div class="p-info">' + info + "</div></div>";
    });
    return rows.join("");
  }
  function seatTurn(v, s) {
    if (v.game === "blackjack") return v.turn && v.turn.seat === s.n;
    if (v.game === "poker") return v.toAct === s.n;
    if (v.game === "craps") return v.shooter === s.n;
    if (v.game === "pool") return !!v.pool && v.pool.turn === s.n && v.phase === "aim";
    return false;
  }
  function seatInfo(v, s) {
    var out = [];
    if (v.game === "blackjack") {
      if (s.hands && s.hands.length) {
        s.hands.forEach(function (h) {
          out.push('<span class="mini-cards">' + h.cards.map(function (c) { return '<img src="cards/' + (c === "??" ? "back" : c) + '.webp">'; }).join("") +
            '</span> <span class="p-amt">' + h.total + "</span> bet " + fmt(h.bet) + (h.result ? ' <span class="tag ' + (h.result === "win" || h.result === "blackjack" ? "win" : h.result === "push" ? "" : "lose") + '">' + h.result + "</span>" : ""));
        });
      } else if (s.bet) out.push('bet <span class="p-amt">' + fmt(s.bet) + "</span>" + (s.ready ? ' <span class="tag gold">ready</span>' : ""));
      else out.push("no bet");
    } else if (v.game === "baccarat") {
      var b = s.bets || {}, parts = [];
      ["player", "banker", "tie", "ppair", "bpair"].forEach(function (k) { if (b[k]) parts.push(k.replace("ppair", "P pair").replace("bpair", "B pair") + " " + fmt(b[k])); });
      out.push(parts.length ? '<span class="p-amt">' + parts.join(", ") + "</span>" : "no bet");
      if (s.ready) out.push('<span class="tag gold">ready</span>');
    } else if (v.game === "roulette") {
      out.push(s.total ? 'on the layout <span class="p-amt">' + fmt(s.total) + "</span> (" + (s.bets || []).length + " bets)" : "no bet");
      if (s.ready) out.push('<span class="tag gold">ready</span>');
    } else if (v.game === "craps") {
      out.push(s.total ? 'on the table <span class="p-amt">' + fmt(s.total) + "</span>" : "no bet");
      if (s.shooter) out.push('<span class="tag gold">shooter</span>');
    } else if (v.game === "pool") {
      var g = v.pool && v.pool.groups ? v.pool.groups[s.n - 1] : null;
      out.push(g ? (g === "solids" ? "solids" : "stripes") : (v.pool && v.pool.practice ? "practice" : "open table"));
      if (v.pool && v.pool.wins) out.push('wins <span class="p-amt">' + v.pool.wins[s.n - 1] + "</span>");
    } else if (v.game === "poker") {
      out.push('stack <span class="p-amt">' + fmt(s.stack) + "</span>");
      if (s.bet) out.push("bet " + fmt(s.bet));
      if (v.button === s.n) out.push('<span class="tag gold">dealer</span>');
      if (v.sbSeat === s.n && s.inHand) out.push('<span class="tag">SB</span>');
      if (v.bbSeat === s.n && s.inHand) out.push('<span class="tag">BB</span>');
      if (s.allin) out.push('<span class="tag lose">all in</span>');
      if (s.folded) out.push('<span class="tag">fold</span>');
      if (s.out) out.push('<span class="tag">sitting out</span>');
      if (s.last && !s.folded) out.push('<span class="muted">' + esc(s.last) + "</span>");
      if (s.cards && s.shown) out.push('<span class="mini-cards">' + s.cards.map(function (c) { return '<img src="cards/' + c + '.webp">'; }).join("") + "</span>");
      if (s.hand) out.push('<span class="p-amt">' + esc(s.hand) + "</span>");
      if (s.won) out.push('<span class="tag win">wins ' + fmt(s.won) + "</span>");
    }
    return out.join(" ");
  }

  // ------------------------------------------------------------------ BLACKJACK
  function renderBlackjack(v) {
    var m = me(), ph = v.phase, can = v.you.can || {};
    var d = v.dealer || { cards: [] };
    var html = '<div class="bj-dealer"><div class="label">Dealer</div><div class="cards">' +
      (d.cards.length ? d.cards.map(function (c) { return card(c); }).join("") : card(null, "slot")) + "</div>" +
      (d.total != null ? '<span class="total' + (d.total > 21 ? " bust" : d.bj ? " bj" : "") + '">' + (d.bj ? "BJ" : d.total) + "</span>" : "") + "</div>";
    html += '<div class="bj-hands">';
    if (m && m.hands && m.hands.length) {
      m.hands.forEach(function (h, i) {
        var active = v.turn && v.turn.seat === v.you.seat && v.turn.hand === i + 1;
        html += '<div class="bj-hand' + (active ? " active" : "") + '"><div class="cards">' + h.cards.map(function (c) { return card(c); }).join("") +
          '</div><div class="meta"><span class="total' + (h.bust ? " bust" : h.bj ? " bj" : "") + '">' + (h.bj ? "BJ" : (h.soft && h.total <= 21 ? "soft " : "") + h.total) +
          "</span> bet " + fmt(h.bet) + (h.doubled ? " (doubled)" : "") + (h.result ? ' <span class="tag ' + (h.result === "win" || h.result === "blackjack" ? "win" : h.result === "push" ? "" : "lose") + '">' + h.result + "</span>" : "") + "</div></div>";
      });
    } else {
      html += '<div class="row"><div class="label">Your bet</div><span class="total">' + fmt(m ? m.bet : 0) + "</span>" +
        (m && m.ready ? ' <span class="tag gold">ready</span>' : "") + "</div>";
    }
    html += "</div><div class=\"btn-row\">";
    if (ph === "betting" || ph === "idle") {
      html += btn("bet", "B", "Bet " + fmt(S.chip), "gold big") + btn("rebet", "R", "Rebet" + (m && m.last ? " " + fmt(m.last) : ""), "", !(m && m.last)) +
        btn("clear", "X", "Clear", "", !(m && m.bet)) + btn("deal", "Space", "Deal", "gold big", !(m && m.bet) || ph !== "betting");
    } else if (ph === "insurance" && v.you.insurance) {
      html += btn("insure", "I", "Insurance " + fmt(v.you.insurance), "gold big") + btn("noinsure", "N", "No insurance", "big");
    } else if (v.you.can) {
      html += btn("hit", "H", "Hit", "gold big") + btn("stand", "S", "Stand", "big") + btn("double", "D", "Double", "big", !can.double) +
        btn("split", "P", "Split", "big", !can.split);
    } else {
      html += '<span class="muted">' + esc(v.msg || "") + "</span>";
    }
    html += "</div>";
    setHTML("game", html);
  }
  function btn(a, key, label, cls, disabled) {
    return '<button class="btn ' + (cls || "") + '" data-act="' + a + '"' + (disabled ? " disabled" : "") + '><span class="k">' + key + "</span>" + esc(label) + "</button>";
  }

  // ------------------------------------------------------------------ BACCARAT
  var BAC = [["player", "PLAYER", "1 to 1"], ["banker", "BANKER", "0.95 to 1"], ["tie", "TIE", "8 to 1"], ["ppair", "P PAIR", "11 to 1"], ["bpair", "B PAIR", "11 to 1"]];
  function renderBaccarat(v) {
    var m = me(), b = (m && m.bets) || {}, settle = v.phase === "settle";
    var side = function (name, h, key) {
      var win = v.winner === key;
      return '<div class="bac-side' + (win ? " win" : "") + '"><div class="label">' + name + (h && h.total != null ? ' <span class="total">' + h.total + "</span>" : "") +
        '</div><div class="cards">' + ((h && h.cards.length) ? h.cards.map(function (c, i) { return card(c, i === 2 ? "side" : ""); }).join("") : card(null, "slot") + card(null, "slot")) + "</div></div>";
    };
    var road = (v.roads || []).slice(-48).map(function (r) { return '<i class="' + r.w + '"></i>'; }).join("");
    var html = '<div class="bac-wrap"><div class="bac-hands">' + side("Player", v.player, "player") + side("Banker", v.banker, "banker") +
      '</div><div><div class="label">Bead road</div><div class="road">' + road + "</div></div></div>";
    html += '<div class="bac-bets">' + BAC.map(function (x) {
      var won = settle && ((x[0] === "player" && v.winner === "player") || (x[0] === "banker" && v.winner === "banker") || (x[0] === "tie" && v.winner === "tie"));
      return '<div class="bet-box ' + x[0] + (won ? " won" : "") + '" data-spot="' + x[0] + '"><div class="bb-name">' + x[1] + '</div><div class="bb-pay">' + x[2] +
        '</div><div class="bb-amt">' + (b[x[0]] ? fmt(b[x[0]]) : "") + "</div></div>";
    }).join("") + "</div>";
    html += '<div class="btn-row">' + btn("deal", "Space", "Deal", "gold big", !hasBets(b) || v.phase !== "betting") +
      btn("rebet", "R", "Rebet", "", !v.you.hasLast) + btn("clear", "X", "Clear", "", !hasBets(b)) + '<span class="muted" style="align-self:center">Click a box to bet ' + fmt(S.chip) + " (P, B, T)</span></div>";
    setHTML("game", html);
  }
  function hasBets(b) { for (var k in b) if (b[k] > 0) return true; return false; }

  // ------------------------------------------------------------------ ROULETTE
  var ROU = { built: false };
  function rouNums(key) {
    var m;
    if ((m = /^n(\d+)$/.exec(key))) return [+m[1]];
    if ((m = /^s(\d+)_(\d+)$/.exec(key))) return [+m[1], +m[2]];
    if ((m = /^st(\d+)$/.exec(key))) { var a = +m[1]; return [a, a + 1, a + 2]; }
    if ((m = /^c(\d+)$/.exec(key))) { a = +m[1]; return [a, a + 1, a + 3, a + 4]; }
    if ((m = /^l(\d+)$/.exec(key))) { a = +m[1]; return [a, a + 1, a + 2, a + 3, a + 4, a + 5]; }
    if (key === "t012") return [0, 1, 2];
    if (key === "t023") return [0, 2, 3];
    if (key === "f4") return [0, 1, 2, 3];
    var out = [], n;
    for (n = 1; n <= 36; n++) {
      if ((key === "red" && REDS[n]) || (key === "black" && !REDS[n]) || (key === "odd" && n % 2) || (key === "even" && !(n % 2)) ||
        (key === "low" && n <= 18) || (key === "high" && n >= 19) || (key.indexOf("doz") === 0 && Math.ceil(n / 12) === +key.slice(3)) ||
        (key.indexOf("col") === 0 && (n - +key.slice(3)) % 3 === 0)) out.push(n);
    }
    return out;
  }
  var ROU_LABEL = { doz1: "1st 12", doz2: "2nd 12", doz3: "3rd 12", col1: "2 to 1", col2: "2 to 1", col3: "2 to 1", low: "1-18", high: "19-36",
    even: "EVEN", odd: "ODD", red: "RED", black: "BLACK" };
  function rouLabel(key) {
    var n = rouNums(key);
    if (/^n/.test(key)) return "Straight " + n[0] + " (35 to 1)";
    if (/^s/.test(key)) return "Split " + n.join("/") + " (17 to 1)";
    if (/^st/.test(key)) return "Street " + n[0] + "-" + n[2] + " (11 to 1)";
    if (/^c/.test(key) && key !== "col1" && key !== "col2" && key !== "col3") return "Corner " + n.join("-") + " (8 to 1)";
    if (/^l/.test(key) && key !== "low") return "Line " + n[0] + "-" + n[5] + " (5 to 1)";
    if (key === "t012" || key === "t023") return "Trio " + n.join("-") + " (11 to 1)";
    if (key === "f4") return "First four 0-1-2-3 (8 to 1)";
    if (/^col/.test(key)) return "Column " + key.slice(3) + " (2 to 1)";
    if (/^doz/.test(key)) return ROU_LABEL[key] + " (2 to 1)";
    return (ROU_LABEL[key] || key) + " (1 to 1)";
  }
  function buildRoulette() {
    var g = '<div class="rou"><div class="rou-board" id="rou-board"><div class="rou-grid" id="rou-grid"><div class="rcell zero" data-key="n0"><span class="rnum">0</span></div>';
    for (var r = 0; r < 3; r++) {
      for (var c = 1; c <= 12; c++) {
        var n = 3 * c - r;
        g += '<div class="rcell ' + colorOf(n) + '" data-n="' + n + '" style="grid-row:' + (r + 1) + ";grid-column:" + (c + 1) + '"><span class="rnum">' + n + "</span></div>";
      }
      g += '<div class="rcell col" data-key="col' + (3 - r) + '" style="grid-row:' + (r + 1) + ';grid-column:14">2 to 1</div>';
    }
    g += '</div><div class="rou-doz"><div></div><div class="rcell" data-key="doz1">1st 12</div><div class="rcell" data-key="doz2">2nd 12</div><div class="rcell" data-key="doz3">3rd 12</div><div></div></div>';
    g += '<div class="rou-out"><div></div><div class="rcell" data-key="low">1-18</div><div class="rcell" data-key="even">EVEN</div><div class="rcell red" data-key="red"><span class="rnum" style="width:60px;border-radius:8px">RED</span></div>' +
      '<div class="rcell black" data-key="black"><span class="rnum" style="width:70px;border-radius:8px">BLACK</span></div><div class="rcell" data-key="odd">ODD</div><div class="rcell" data-key="high">19-36</div><div></div></div>';
    g += '<div id="rou-marks"></div><div id="rou-hover" class="rou-hover hidden"></div></div>';
    g += '<div class="rou-side"><div class="rou-top"><div id="rou-result" class="rou-result empty">-</div><div class="hist" id="rou-hist"></div></div>' +
      '<div class="rou-btns" id="rou-btns"></div></div></div>';
    S.cache.game = null;
    ["rou-marks", "rou-hist", "rou-btns"].forEach(function (k) { delete S.cache[k]; });
    $("game").innerHTML = g;
    ROU.built = true;
    var board = $("rou-board");
    board.addEventListener("mousemove", function (e) { rouHover(e); });
    board.addEventListener("mouseleave", function () { rouHighlight([]); $("rou-hover").className = "rou-hover hidden"; });
    board.addEventListener("click", function (e) {
      var k = rouHit(e);
      if (!k) return;
      if (!S.v || (S.v.phase !== "betting" && S.v.phase !== "idle")) { toast("No more bets.", "error"); return; }
      var cur = 0;
      ((me() || {}).bets || []).forEach(function (b) { if (b.key === k && b.back == null) cur = b.amount; });
      act("bet", { key: k, amount: betAmount(cur) });
    });
  }
  // what a point of the board bets on: inside bets by how close to a line or a corner the click is
  function rouHit(e) {
    var grid = $("rou-grid");
    var rb = grid.getBoundingClientRect();
    var x = e.clientX - rb.left, y = e.clientY - rb.top;
    var t = e.target.closest("[data-key]");
    if (t && t.getAttribute("data-key") !== "n0" && !grid.contains(t)) return t.getAttribute("data-key");
    if (t && t.getAttribute("data-key").indexOf("col") === 0) return t.getAttribute("data-key");
    if (y < 0 || y > rb.height + 6 || x < 0 || x > rb.width) return t ? t.getAttribute("data-key") : null;
    var zw = 58, cw = (rb.width - 2 * 58) / 12, ch = rb.height / 3, E = 0.22;
    var gx = x - zw;
    if (gx < -8) return "n0";
    var c = Math.max(0, Math.min(11, Math.floor(gx / cw))), r = Math.max(0, Math.min(2, Math.floor(y / ch)));
    var fx = (gx - c * cw) / cw, fy = (y - r * ch) / ch;
    if (gx < 0) { fx = 0; c = 0; }
    var n = 3 * (c + 1) - r;
    var L = fx < E, Rt = fx > 1 - E, T = fy < E, B = fy > 1 - E;
    if (y > rb.height - ch * E && r === 2 && B) {            // the outer line: streets and six lines
      if (L && c === 0) return "f4";
      if (L) return "l" + (3 * (c - 1) + 1);
      if (Rt && c < 11) return "l" + (3 * c + 1);
      return "st" + (3 * c + 1);
    }
    var rowN = null;                                          // the number across the horizontal line
    if (T && r > 0) rowN = n + 1;
    if (B && r < 2) rowN = n - 1;
    if (L && c === 0) {                                       // the line against the zero
      if (rowN != null) return (Math.min(n, rowN) === 1) ? "t012" : "t023";
      return "s0_" + n;
    }
    var colN = null;
    if (L && c > 0) colN = n - 3;
    if (Rt && c < 11) colN = n + 3;
    if (colN != null && rowN != null) {
      var four = [n, colN, rowN, rowN + (colN - n)];
      return "c" + Math.min.apply(null, four);
    }
    if (colN != null) return "s" + Math.min(n, colN) + "_" + Math.max(n, colN);
    if (rowN != null) return "s" + Math.min(n, rowN) + "_" + Math.max(n, rowN);
    return "n" + n;
  }
  function rouHighlight(nums) {
    var set = {};
    nums.forEach(function (n) { set[n] = 1; });
    Array.prototype.forEach.call(document.querySelectorAll("#rou-grid .rcell"), function (el) {
      var n = el.hasAttribute("data-n") ? +el.getAttribute("data-n") : (el.getAttribute("data-key") === "n0" ? 0 : -1);
      el.classList.toggle("hl", n >= 0 && !!set[n]);
    });
  }
  function rouHover(e) {
    var k = rouHit(e);
    var h = $("rou-hover");
    if (!k) { h.className = "rou-hover hidden"; rouHighlight([]); return; }
    rouHighlight(rouNums(k));
    var br = $("rou-board").getBoundingClientRect();
    h.className = "rou-hover";
    h.style.left = (e.clientX - br.left) + "px";
    h.style.top = (e.clientY - br.top) + "px";
    h.textContent = rouLabel(k) + " - " + fmt(S.chip);
  }
  // where a bet's chip sits on the board (px from the board's corner)
  function rouPos(key) {
    var grid = $("rou-grid");
    var W = grid.clientWidth, H = grid.clientHeight, cw = (W - 116) / 12, ch = H / 3;
    var cellXY = function (n) { if (n === 0) return [29, H / 2]; var c = Math.ceil(n / 3), r = 3 - ((n - 1) % 3) - 1; return [58 + (c - 0.5) * cw, (r + 0.5) * ch]; };
    var m, nums = rouNums(key);
    if ((m = /^st(\d+)$/.exec(key))) return [cellXY(+m[1])[0], H];
    if ((m = /^l(\d+)$/.exec(key))) return [(cellXY(+m[1])[0] + cellXY(+m[1] + 3)[0]) / 2, H];
    if (key === "f4") return [58, H];
    if (key === "t012") return [58, (cellXY(1)[1] + cellXY(2)[1]) / 2];
    if (key === "t023") return [58, (cellXY(2)[1] + cellXY(3)[1]) / 2];
    if (/^[nsc]\d/.test(key)) {
      if (/^s0_/.test(key)) return [58, cellXY(nums[1])[1]];
      var sx = 0, sy = 0;
      nums.forEach(function (n) { var p = cellXY(n); sx += p[0]; sy += p[1]; });
      return [sx / nums.length, sy / nums.length];
    }
    var el = document.querySelector('#rou-board [data-key="' + key + '"]');
    if (!el) return null;
    var br = $("rou-board").getBoundingClientRect(), r2 = el.getBoundingClientRect();
    return [r2.left - br.left + r2.width / 2, r2.top - br.top + r2.height / 2];
  }
  function renderRoulette(v) {
    if (!ROU.built || !$("rou-grid")) buildRoulette();
    var marks = "";
    v.seats.forEach(function (s, i) {
      (s.bets || []).forEach(function (b) {
        var p = rouPos(b.key);
        if (!p) return;
        var off = s.me ? [0, 0] : [(i - 1) * 7, -6];
        var won = v.phase === "settle" && b.back > 0;
        if (v.phase === "settle" && b.back === 0) return;
        marks += '<div class="rmark ' + (s.me ? "mine" : "other") + '" style="left:' + (p[0] + off[0]) + "px;top:" + (p[1] + off[1]) + 'px">' +
          chipHTML(topChip(b.amount), "small") + (s.me ? '<span class="amt">' + fmt(won ? b.back : b.amount) + "</span>" : "") + "</div>";
      });
    });
    setHTML("rou-marks", marks);
    Array.prototype.forEach.call(document.querySelectorAll("#rou-grid .rcell"), function (el) {
      var n = el.hasAttribute("data-n") ? +el.getAttribute("data-n") : (el.getAttribute("data-key") === "n0" ? 0 : -1);
      el.classList.toggle("win", v.result != null && n === v.result);
    });
    var res = $("rou-result");
    if (v.result != null) { res.className = "rou-result " + colorOf(v.result); res.textContent = v.result; }
    else if (v.phase === "spinning") { res.className = "rou-result spin"; res.textContent = ""; }
    else { var hl = (v.history || [])[(v.history || []).length - 1]; res.className = "rou-result empty " + (hl != null ? colorOf(hl) : ""); res.textContent = hl != null ? hl : "-"; }
    setHTML("rou-hist", (v.history || []).slice(0, -1).slice(-9).reverse().map(function (n) { return '<b class="' + colorOf(n) + '">' + n + "</b>"; }).join(""));
    var m = me(), open = v.phase === "betting" || v.phase === "idle";
    setHTML("rou-btns", btn("spin", "Space", "Spin", "gold wide", !(m && m.total) || v.phase !== "betting") + btn("undo", "U", "Undo", "", !open || !(m && m.total)) +
      btn("clear", "X", "Clear", "", !open || !(m && m.total)) + btn("rebet", "R", "Rebet", "", !open || !v.you.hasLast || (m && m.total > 0)) +
      btn("double", "D", "Double", "", !open || !(m && m.total)));
  }
  function topChip(amount) { for (var i = CHIPS.length - 1; i >= 0; i--) if (amount >= CHIPS[i]) return CHIPS[i]; return 1; }

  // ------------------------------------------------------------------ CRAPS
  var CRAPS = { built: false };
  var PIPS = { 1: [4], 2: [0, 8], 3: [0, 4, 8], 4: [0, 2, 6, 8], 5: [0, 2, 4, 6, 8], 6: [0, 2, 3, 5, 6, 8] };
  function die(n, rolling) {
    var html = '<div class="die' + (rolling ? " rolling" : "") + '">';
    for (var i = 0; i < 9; i++) html += '<i style="visibility:' + ((PIPS[n] || []).indexOf(i) >= 0 ? "visible" : "hidden") + '"></i>';
    return html + "</div>";
  }
  function crapsSpot(key, label, pay, cls) {
    return '<div class="cr-spot ' + (cls || "") + '" data-spot="' + key + '">' + label + '<span class="pay">' + pay + '</span><span class="amt" data-amt="' + key + '"></span></div>';
  }
  function buildCraps() {
    var b = '<div class="craps"><div class="cr-board" id="cr-board">';
    [[4, "9:5"], [5, "7:5"], [6, "7:6"], [8, "7:6"], [9, "7:5"], [10, "9:5"]].forEach(function (p) { b += crapsSpot("place" + p[0], p[0] === 6 ? "SIX" : p[0] === 9 ? "NINE" : p[0], "place " + p[1]); });
    b += crapsSpot("field", "FIELD &middot; 2 3 4 9 10 11 12", "1:1, 2 pays 2:1, 12 pays 3:1", "full");
    [[4, "7:1"], [6, "9:1"], [8, "9:1"], [10, "7:1"]].forEach(function (p) { b += crapsSpot("hard" + p[0], "HARD " + p[0], p[1]); });
    b += crapsSpot("any7", "ANY 7", "4:1") + crapsSpot("anycraps", "ANY CRAPS", "7:1");
    b += crapsSpot("dontpass", "DON'T PASS", "1:1, 12 pushes", "wide") + crapsSpot("odds", "ODDS", "true odds, behind the line", "wide");
    b += crapsSpot("pass", "PASS LINE", "1:1", "full");
    b += '</div><div class="cr-side"><div id="cr-puck" class="puck off">OFF</div><div class="dice" id="cr-dice"></div><div id="cr-sum" class="label"></div>' +
      '<div class="hist" id="cr-hist"></div><div class="btn-row" id="cr-btns"></div><div class="muted" style="font-size:14px;text-align:center">Click to bet ' +
      '- right-click to take a bet down</div></div></div>';
    S.cache.game = null;
    ["cr-dice", "cr-hist", "cr-btns"].forEach(function (k) { delete S.cache[k]; });
    $("game").innerHTML = b;
    CRAPS.built = true;
    $("cr-board").addEventListener("click", function (e) {
      var el = e.target.closest("[data-spot]");
      if (!el) return;
      if (e.shiftKey) act("take", { spot: el.getAttribute("data-spot") });
      else {
        var spot = el.getAttribute("data-spot"), b = ((me() || {}).bets) || {};
        var cur = /^place/.test(spot) ? (b.place || {})[spot.slice(5)] : /^hard/.test(spot) ? (b.hard || {})[spot.slice(4)] : b[spot];
        act("bet", { spot: spot, amount: betAmount(cur, spot === "odds") });
      }
    });
    $("cr-board").addEventListener("contextmenu", function (e) {
      var el = e.target.closest("[data-spot]");
      e.preventDefault();
      if (el) act("take", { spot: el.getAttribute("data-spot") });
    });
  }
  function renderCraps(v) {
    if (!CRAPS.built || !$("cr-board")) buildCraps();
    var m = me(), b = (m && m.bets) || {};
    var amt = function (k) {
      if (/^place/.test(k)) return (b.place || {})[k.slice(5)] || 0;
      if (/^hard/.test(k)) return (b.hard || {})[k.slice(4)] || 0;
      return b[k] || 0;
    };
    Array.prototype.forEach.call(document.querySelectorAll("#cr-board [data-amt]"), function (el) {
      var k = el.getAttribute("data-amt"), a = amt(k);
      el.textContent = a ? fmt(a) : "";
    });
    Array.prototype.forEach.call(document.querySelectorAll("#cr-board .cr-spot"), function (el) {
      var k = el.getAttribute("data-spot");
      el.classList.toggle("point", v.point != null && k === "place" + v.point);
      el.classList.toggle("off", (k === "pass" || k === "dontpass") ? v.point != null : (k === "odds" ? v.point == null : false));
    });
    var pk = $("cr-puck");
    pk.className = "puck " + (v.point ? "on" : "off");
    pk.textContent = v.point ? "ON " + v.point : "OFF - coming out";
    var d = v.dice, rolling = v.phase === "rolling";
    setHTML("cr-dice", d ? die(rolling ? 1 + Math.floor(Math.random() * 6) : d.d1, rolling) + die(rolling ? 1 + Math.floor(Math.random() * 6) : d.d2, rolling) : die(1) + die(1));
    $("cr-sum").textContent = d && !rolling ? (d.d1 + d.d2) + (d.d1 === d.d2 ? " the hard way" : "") : (rolling ? "rolling..." : "");
    setHTML("cr-hist", (v.history || []).slice(-10).reverse().map(function (h) { var s = h[0] + h[1]; return '<b class="' + (s === 7 ? "red" : "black") + '">' + s + "</b>"; }).join(""));
    var shooter = v.you.shooter;
    setHTML("cr-btns", shooter ? btn("roll", "Space", "Roll", "gold big", !v.you.canRoll) + btn("pass_dice", "G", "Give the dice", "", v.phase !== "betting")
      : '<span class="muted">' + (v.shooter && v.seats[v.shooter - 1] && !v.seats[v.shooter - 1].empty ? esc(v.seats[v.shooter - 1].name) + " shoots" : "") + "</span>");
  }

  // ------------------------------------------------------------------ POKER
  function renderPoker(v) {
    var m = me(), y = v.you, t = y.turn;
    var mine = m && m.cards ? m.cards : [];
    var html = '<div class="pk"><div class="pk-mine"><div class="label">Your hand</div><div class="cards">' +
      (mine.length ? mine.map(function (c) { return card(c, "big"); }).join("") : card(null, "big slot") + card(null, "big slot")) +
      '</div><div class="handname">' + esc((m && m.hand) || (m && m.mucked ? "folded" : "")) + '</div></div>';
    var board = v.board || [];
    var slots = "";
    for (var i = 0; i < 5; i++) slots += board[i] ? card(board[i]) : card(null, "slot");
    var pot = v.pot;
    if (v.phase === "showdown" && v.pots && v.pots.length) { pot = 0; v.pots.forEach(function (p) { pot += p.amount || 0; }); }
    html += '<div class="pk-board"><div class="label">Board</div><div class="cards">' + slots + '</div><div class="pk-pot">Pot ' + fmt(pot) + "</div></div>";
    html += '<div style="width:230px;text-align:center"><div class="label">Your stack</div><div class="total" style="font-size:28px;margin-top:6px">' + fmt(y.stack) +
      "</div>" + (t ? '<div class="muted" style="margin-top:8px">' + (t.toCall > 0 ? "To call " + fmt(t.toCall) : "No bet to you") + "</div>" : "") + "</div></div>";
    html += '<div class="pk-actions">';
    if (t) {
      var lo = t.minTo, hi = t.maxTo;
      if (S.raiseTo == null || S.raiseTo < lo || S.raiseTo > hi) S.raiseTo = lo;
      html += '<div class="btn-row" style="margin-top:0">' + btn("fold", "F", "Fold", "big") +
        (t.canCheck ? btn("check", "C", "Check", "big") : btn("call", "C", "Call " + fmt(t.toCall), "big")) +
        (t.canRaise ? btn("raise", "R", (t.current > 0 ? "Raise to " : "Bet ") + fmt(S.raiseTo), "gold big") : "") + btn("allin", "A", "All in " + fmt(hi), "big") + "</div>";
      if (t.canRaise && hi > lo) {
        html += '<div class="raise"><input type="range" id="pk-range" min="' + lo + '" max="' + hi + '" step="' + Math.max(1, v.blinds[1] / 2) + '" value="' + S.raiseTo + '">' +
          '<input type="number" id="pk-num" min="' + lo + '" max="' + hi + '" value="' + S.raiseTo + '">' +
          '<button class="btn ghost" data-size="min">Min</button><button class="btn ghost" data-size="half">1/2 pot</button>' +
          '<button class="btn ghost" data-size="pot">Pot</button></div>';
      }
    } else {
      var between = v.phase === "between" || v.phase === "idle" || v.phase === "showdown" || !(y.inHand);
      html += '<div class="btn-row" style="margin-top:0">' + (y.out ? btn("back", "I", "I'm back", "gold") : btn("sitout", "O", y.wantOut ? "Sitting out next hand" : "Sit out next hand", "", !!y.wantOut)) +
        btn("topup", "T", "Top up to " + fmt(y.buyMax), "", !y.canTopUp || !between) + '<span class="muted" style="align-self:center">' + esc(v.msg || "") + "</span></div>";
    }
    html += "</div>";
    setHTML("game", html);
    var range = $("pk-range"), num = $("pk-num");
    if (range && !range._wired) {
      range._wired = true;
      range.addEventListener("input", function () { S.raiseTo = +range.value; num.value = range.value; updRaise(); });
      num.addEventListener("change", function () { S.raiseTo = Math.max(+num.min, Math.min(+num.max, Math.round(+num.value || 0))); range.value = S.raiseTo; updRaise(); });
    }
  }
  function updRaise() {
    var b = document.querySelector('#game [data-act="raise"]');
    var t = S.v && S.v.you.turn;
    if (b && t) { b.innerHTML = '<span class="k">R</span>' + (t.current > 0 ? "Raise to " : "Bet ") + fmt(S.raiseTo); S.cache.game = null; }
  }
  function pokerSize(kind) {
    var v = S.v, t = v && v.you.turn;
    if (!t) return;
    var call = t.toCall, potAfter = t.pot + call;
    var to = kind === "min" ? t.minTo : kind === "half" ? t.current + Math.floor(potAfter / 2) : t.current + potAfter;
    S.raiseTo = Math.max(t.minTo, Math.min(t.maxTo, to));
    var r = $("pk-range"), n = $("pk-num");
    if (r) r.value = S.raiseTo;
    if (n) n.value = S.raiseTo;
    updRaise();
  }

  // ------------------------------------------------------------------ the state comes in
  function renderPool(v) {
    if (!window.CPPool) { setHTML("game", '<div class="muted">The pool screen did not load.</div>'); return; }
    window.CPPool.render(v, { act: act, emit: emit, toast: toast, sfx: sfx, banner: banner });
  }
  // r36: the slot machines (web/slots.js)
  function renderSlots(v) {
    if (!window.CPSlots) { setHTML("game", '<div class="muted">The slot machine screen did not load.</div>'); return; }
    window.CPSlots.render(v, { act: act, emit: emit, toast: toast, sfx: sfx, banner: banner, wallet: wallet });
  }
  var RENDER = { blackjack: renderBlackjack, baccarat: renderBaccarat, roulette: renderRoulette, craps: renderCraps, poker: renderPoker, pool: renderPool,
                 slots: renderSlots };
  function onState(v) {
    if (!S.seated || v.id !== S.seated.table) return;
    norm(v);
    S.prev = S.v;
    S.v = v;
    if (v.game === "slots" && window.CPSlots) {
      // r36: the chips shown while the reels turn are the stake taken, not yet the win (added when they stop)
      var shown = window.CPSlots.walletShown(v);
      if (typeof shown === "number") wallet(shown);
    } else if (v.you && typeof v.you.chips === "number") wallet(v.you.chips);
    var seat = v.you && v.you.seat;
    $("tb-game").textContent = v.game === "slots" && v.slots && v.slots.theme ? v.slots.theme.name : (GAME[v.game] || v.game);
    document.body.classList.toggle("game-pool", v.game === "pool");
    document.body.classList.toggle("game-slots", v.game === "slots");
    $("tb-sub").textContent = (v.room || "") + " - " + (v.game === "pool" ? "a friendly game, no chips" : v.game === "poker" ? "blinds " + fmt(v.limits[0]) + "/" + fmt(v.limits[1]) : fmt(v.limits[0]) + " - " + fmt(v.limits[1])) +
      (seat ? " - seat " + seat : "") + (v.tier === "high" ? " - high limit" : "");
    $("tb-msg").textContent = v.msg || "";
    setTimer(v);
    setHTML("players-list", playersHTML(v));
    try { RENDER[v.game](v); } catch (e) { log("render " + v.game + ": " + e.message); }
    sounds(S.prev, v);
    results(S.prev, v);
    renderRack();
  }
  function countCards(v) {
    if (!v) return 0;
    var n = 0;
    (v.seats || []).forEach(function (s) { (s.hands || []).forEach(function (h) { n += h.cards.length; }); if (s.cards) n += s.cards.length; });
    if (v.dealer) n += v.dealer.cards.length;
    if (v.player) n += v.player.cards.length;
    if (v.banker) n += v.banker.cards.length;
    if (v.board) n += v.board.length;
    return n;
  }
  function sounds(a, b) {
    if (!a || a.id !== b.id) return;
    if (countCards(b) > countCards(a)) sfx("card");
    if (myTurn() && !(function () { var s = S.v; S.v = a; var r = myTurn(); S.v = s; return r; })()) sfx("tick");
  }
  function results(a, b) {
    var m = me();
    if (!m || b.game === "pool" || b.game === "slots") return;
    var key = b.id + ":" + b.phase + ":" + (b.handNo || "") + ":" + ((b.history || []).length) + ":" + ((b.roads || []).length) + ":" + (b.dice ? b.dice.id : "");
    var settled = (b.game === "blackjack" || b.game === "baccarat" || b.game === "roulette") ? b.phase === "settle" : (b.game === "craps" ? b.phase === "result" : b.phase === "showdown");
    if (!settled || S.lastBanner === key) return;
    if (a && a.phase === b.phase && S.lastBanner !== "") return;
    S.lastBanner = key;
    if (b.game === "poker") {
      if (m.won) banner("You win", "+" + fmt(m.won) + (m.hand ? " - " + m.hand : ""), "");
      return;
    }
    if (typeof m.net !== "number") return;
    if (b.game === "craps") {
      var ev = (m.ev || []).filter(function (e) { return e.result !== "push" || true; });
      if (!ev.length) return;
      var NAMES = { pass: "Pass line", dontpass: "Don't pass", odds: "Odds", field: "Field", any7: "Any 7", anycraps: "Any craps" };
      var txt = ev.map(function (e) {
        var nm = NAMES[e.bet] || e.bet.replace(/^place/, "Place ").replace(/^hard/, "Hard ");
        return nm + (e.result === "win" ? " wins +" + fmt(e.profit) : e.result === "push" ? " pushes" : " loses " + fmt(e.stake));
      }).join(", ");
      toast(txt, m.net > 0 ? "win" : m.net < 0 ? "error" : "");
      if (m.net >= (b.limits[0] || 10) * 5) banner("You win", "+" + fmt(m.net), ""); else sfx(m.net > 0 ? "win" : "click");
      return;
    }
    var bj = b.game === "blackjack" && (m.hands || []).some(function (h) { return h.result === "blackjack"; });
    if (m.net > 0) banner(bj ? "Blackjack" : "You win", "+" + fmt(m.net), "");
    else if (m.net < 0) banner(b.game === "roulette" ? "No win" : "Dealer wins", fmt(m.net), "lose");
    else if (b.game !== "craps") banner("Push", "Your stake comes back", "neutral");
  }

  // ------------------------------------------------------------------ buttons, keys, the mouse
  $("game").addEventListener("click", function (e) {
    var b = e.target.closest("button[data-act]");
    if (b && !b.disabled) {
      var a = b.getAttribute("data-act");
      return doAct(a);
    }
    var s = e.target.closest("[data-size]");
    if (s) return pokerSize(s.getAttribute("data-size"));
    var box = e.target.closest(".bet-box");
    if (box && S.v && S.v.game === "baccarat") { var sp = box.getAttribute("data-spot"); act("bet", { spot: sp, amount: betAmount(((me() || {}).bets || {})[sp]) }); }
  });
  $("game").addEventListener("contextmenu", function (e) { e.preventDefault(); });
  function doAct(a) {
    var v = S.v;
    if (!v) return;
    if (a === "bet") { var mm = me(); return act("bet", { amount: betAmount(mm ? mm.bet : 0) }); }
    if (a === "raise") return act("raise", { to: S.raiseTo });
    if (a === "back") return act("sitout", { on: false });
    if (a === "sitout") return act("sitout", { on: true });
    if (a === "topup") return act("topup", { amount: (v.you.buyMax || 0) - (v.you.stack || 0) });
    act(a);
  }
  var KEYS = {
    blackjack: { b: "bet", r: "rebet", x: "clear", " ": "deal", enter: "deal", h: "hit", s: "stand", d: "double", p: "split", i: "insure", n: "noinsure" },
    baccarat: { " ": "deal", enter: "deal", r: "rebet", x: "clear" },
    roulette: { " ": "spin", enter: "spin", u: "undo", x: "clear", r: "rebet", d: "double" },
    craps: { " ": "roll", enter: "roll", g: "pass_dice" },
    poker: { f: "fold", c: "call", r: "raise", a: "allin", o: "sitout", i: "back", t: "topup" }
  };
  function leave() {
    var v = S.v, m = me();
    var risky = v && m && ((v.game === "poker" && m.inHand && !m.folded && v.phase !== "between" && v.phase !== "idle") ||
      (v.game === "craps" && v.point && m.bets && m.bets.pass > 0));
    if (risky && performance.now() - S.leaveArmed > 3000) {
      S.leaveArmed = performance.now();
      toast(v.game === "poker" ? "Press again to stand up: your hand will be folded." : "Press again to stand up: your pass line bet stays with the house.", "error");
      return;
    }
    S.leaveArmed = 0;
    emit("leave", {});
  }
  document.addEventListener("keydown", function (e) {
    var k = (e.key || "").toLowerCase();
    if (S.buyin) {
      if (k === "escape" || k === "backspace") { e.preventDefault(); closeBuyin(false); }
      else if (k === "enter") { e.preventDefault(); closeBuyin(true); }
      else if (k === "arrowleft" || k === "arrowright") { var r = $("buyin-range"); r.value = +r.value + (k === "arrowright" ? +r.step : -r.step); updBuyin(); }
      return;
    }
    if (!S.seated) return;
    if (e.target && e.target.tagName === "INPUT" && e.target.type === "number") {
      if (k === "enter") { e.preventDefault(); e.target.blur(); doAct("raise"); }
      return;
    }
    if (k === "backspace" || k === "escape") {
      e.preventDefault();
      if (S.helpOpen) { toggleHelp(); return; }
      return leave();
    }
    if (k === "v") return emit("camera", { mode: "next" });
    if (k === "f1" || k === "tab") { e.preventDefault(); return toggleHelp(); }
    if (k === "m") { S.sound = !S.sound; $("sound-state").textContent = S.sound ? "on" : "off"; return; }
    if (k >= "1" && k <= "7" && k.length === 1 && !(S.v && (S.v.game === "pool" || S.v.game === "slots"))) return pickChip(+k - 1);
    var v = S.v;
    if (!v) return;
    if (v.game === "baccarat" && (k === "p" || k === "b" || k === "t")) { var spk = { p: "player", b: "banker", t: "tie" }[k]; return act("bet", { spot: spk, amount: betAmount(((me() || {}).bets || {})[spk]) }); }
    if (v.game === "poker" && k === "c") return doAct(v.you.turn && v.you.turn.canCheck ? "check" : "call");
    if (v.game === "pool" && window.CPPool && window.CPPool.key(k, e)) return;
    if (v.game === "slots" && window.CPSlots && window.CPSlots.key(k, e)) return;
    var a = (KEYS[v.game] || {})[k === "enter" ? "enter" : k];
    if (a) {
      e.preventDefault();
      var b = document.querySelector('#game button[data-act="' + a + '"]');
      if (b && b.disabled) return;
      doAct(a);
    }
  });
  // the free camera: drag with the right button, the wheel zooms
  var drag = null, acc = { dx: 0, dy: 0, z: 0 };
  document.addEventListener("mousedown", function (e) { if (e.button === 2 && S.seated && S.camera === "free") drag = { x: e.clientX, y: e.clientY }; });
  document.addEventListener("mouseup", function () { drag = null; });
  document.addEventListener("mousemove", function (e) {
    if (!drag) return;
    acc.dx += e.clientX - drag.x; acc.dy += e.clientY - drag.y;
    drag = { x: e.clientX, y: e.clientY };
  });
  document.addEventListener("wheel", function (e) {
    // (the pool table's wheel is the cue's power, not the camera's zoom)
    if (S.seated && S.camera === "free" && !e.target.closest(".panel") && e.target.id !== "pool-canvas") acc.z += e.deltaY > 0 ? 1 : -1;
  }, { passive: true });
  document.addEventListener("contextmenu", function (e) { if (S.seated) e.preventDefault(); });
  setInterval(function () {
    if (acc.dx || acc.dy || acc.z) { emit("orbit", { dx: acc.dx, dy: acc.dy, zoom: acc.z }); acc = { dx: 0, dy: 0, z: 0 }; }
  }, 33);
  $("btn-leave").addEventListener("click", leave);
  $("btn-cam").addEventListener("click", function () { emit("camera", { mode: "next" }); });
  $("btn-help").addEventListener("click", toggleHelp);
  $("btn-sound").addEventListener("click", function () { S.sound = !S.sound; $("sound-state").textContent = S.sound ? "on" : "off"; });

  var HELP = {
    blackjack: [["B", "bet the chosen chip"], ["Space / Enter", "deal"], ["R / X", "rebet / clear"], ["H S D P", "hit, stand, double, split"], ["I / N", "insurance / no insurance"]],
    baccarat: [["Click a box / P B T", "bet the chosen chip on Player, Banker, Tie"], ["Space / Enter", "deal"], ["R / X", "rebet / clear"]],
    roulette: [["Click the layout", "numbers, the lines between them (splits), the corners, the outer edge (streets, six lines)"], ["Space / Enter", "spin"], ["U X R D", "undo, clear, rebet, double"]],
    craps: [["Click / right-click", "bet / take a bet down"], ["Space / Enter", "roll (the shooter)"], ["G", "give the dice to the next player"]],
    poker: [["F C R A", "fold, check or call, raise (the slider), all in"], ["O / I", "sit out / back"], ["T", "top up between hands"]],
    pool: [["Mouse", "aim: the cue follows the pointer; a click locks / unlocks the aim"], ["Wheel / W S", "power"], ["Z / X", "draw / follow (spin)"],
           ["A D / arrows", "fine aim (Shift: coarse)"], ["Space", "shoot"], ["Ball in hand", "move the pointer, click to put the cue ball down (the kitchen, left of the line, for the break)"]]
  };
  function toggleHelp() {
    S.helpOpen = !S.helpOpen;
    var el = $("help");
    if (!S.helpOpen) { el.className = "panel help hidden"; return; }
    var g = S.seated ? S.seated.game : "blackjack";
    if (g === "slots" && window.CPSlots) HELP.slots = window.CPSlots.help;
    var rows = (HELP[g] || []).concat(g === "pool" || g === "slots" ? [["V", "camera: seat, table, dealer, wide, free (right-drag, wheel)"]] : [["1 - 7", "choose a chip: 1, 5, 25, 100, 500, 1K, 5K"], ["V", "camera: seat, table, dealer, wide, free (right-drag, wheel)"]]).concat([
      ["M", "sound on/off"], ["Backspace / Esc", "stand up"]]);
    el.innerHTML = "<h3>" + esc(GAME[g]) + "</h3><table>" + rows.map(function (r) { return '<tr><td><span class="k">' + esc(r[0]) + "</span></td><td>" + esc(r[1]) + "</td></tr>"; }).join("") + "</table>";
    el.className = "panel help";
  }

  // ------------------------------------------------------------------ the poker buy-in
  function openBuyin(b) {
    S.buyin = b;
    $("buyin-title").textContent = b.title || "Texas Hold'em";
    $("buyin-sub").textContent = (b.room || "") + " - " + (b.limits || "");
    var r = $("buyin-range");
    var max = Math.min(b.max, Math.floor(b.chips / b.step) * b.step);
    r.min = b.min; r.max = Math.max(b.min, max); r.step = b.step; r.value = Math.min(b.default, r.max);
    $("buyin-min").textContent = fmt(b.min);
    $("buyin-max").textContent = fmt(b.max);
    $("buyin-note").textContent = b.chips < b.min ? "You need at least " + fmt(b.min) + " chips: visit the cashier." : "You have " + fmt(b.chips) + " chips.";
    $("buyin-ok").disabled = b.chips < b.min;
    updBuyin();
    $("buyin").className = "modal";
  }
  function updBuyin() { $("buyin-amount").textContent = fmt(+$("buyin-range").value); }
  function closeBuyin(ok) {
    var b = S.buyin;
    S.buyin = null;
    $("buyin").className = "modal hidden";
    if (!b) return;
    if (ok && b.chips >= b.min) emit("buyin", { ok: true, amount: +$("buyin-range").value });
    else emit("buyin", { ok: false });
  }
  $("buyin-range").addEventListener("input", updBuyin);
  $("buyin-ok").addEventListener("click", function () { closeBuyin(true); });
  $("buyin-cancel").addEventListener("click", function () { closeBuyin(false); });

  // ------------------------------------------------------------------ messages from the game
  function seatedUI(info) {
    S.seated = info;
    S.v = null; S.prev = null; S.cache = {}; S.raiseTo = null; S.lastBanner = ""; S.leaveArmed = 0;
    ROU.built = false; CRAPS.built = false;
    $("hint").className = "hint hidden";
    $("table").className = "";
    $("tb-game").textContent = info.title;
    $("tb-sub").textContent = (info.room || "") + " - " + (info.limitsText || "") + " - seat " + info.seat;
    $("tb-msg").textContent = "";
    $("game").innerHTML = '<div class="muted" style="text-align:center;padding-top:80px">Taking your seat...</div>';
    if (info.game !== "poker" && info.limits) {
      S.chip = CHIPS[CHIPS.length - 1];
      for (var i = CHIPS.length - 1; i >= 0; i--) if (CHIPS[i] >= info.limits[0]) S.chip = CHIPS[i];
    }
    $("rack").className = (info.game === "poker" || info.game === "pool" || info.game === "slots") ? "panel hidden" : "panel";
    document.body.classList.toggle("game-pool", info.game === "pool");
    document.body.classList.toggle("game-slots", info.game === "slots");
    if (window.CPSlots) window.CPSlots.reset();
    $("game").className = "panel " + info.game;
    $("players").className = "panel" + (info.seats > 4 ? " compact" : "");
    if (typeof info.chips === "number") wallet(info.chips);
    S.camera = info.camera || "seat";
    $("cam-mode").textContent = S.camera;
    sfx("chip");
  }
  function leftUI(m) {
    S.seated = null; S.v = null; S.timerEnd = 0;
    if (window.CPSlots) window.CPSlots.reset();
    document.body.classList.remove("game-slots");
    $("table").className = "hidden";
    $("banner").className = "banner hidden";
    clearTimeout(bannerTimer);
    if (S.helpOpen) toggleHelp();
    if (m && typeof m.chips === "number") wallet(m.chips);
    showHint(S.hint);
  }
  var handlers = {
    init: function (m) { if (typeof m.chips === "number") wallet(m.chips); log("screen up: " + (m.version || "?") + ", tables " + (m.build || "?")); },
    hint: showHint,
    seated: seatedUI,
    left: leftUI,
    state: onState,
    wallet: function (w) { if (typeof w.chips === "number") wallet(w.chips); },
    toast: function (m) { toast(m.text, m.kind); if (m.kind === "win") sfx("win"); },
    refused: function (m) { toast(m.text || "Not now.", "error"); },
    buyin: openBuyin,
    camera: function (m) { S.camera = m.mode; $("cam-mode").textContent = m.mode; if (m.mode === "free") toast("Free camera: drag with the right mouse button, wheel to zoom.", ""); }
  };
  if (O && O.on) {
    Object.keys(handlers).forEach(function (ev) {
      O.on(ev, function (payload) {
        try { handlers[ev](payload || {}); } catch (e) { log("handler " + ev + ": " + e.message); }
      });
    });
  }
  window.CasinoUI = { handlers: handlers, S: S, rouHit: rouHit, rouNums: rouNums, rouPos: rouPos };
  renderRack();
  if (O && O.ready) O.ready();
})();
