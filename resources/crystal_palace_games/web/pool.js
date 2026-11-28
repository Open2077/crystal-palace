/* Crystal Palace Casino: POOL (8-ball) on the table's screen (r29). The table seen from above; the server racks,
 * simulates and judges (server/pool.lua, shared/pool.lua) -- this page only aims and ASKS: "aim" (so the others see the
 * cue), "place" (ball in hand), "shoot", "rerack", "concede". A shot comes back as every ball's segments; they are
 * replayed here with the server's own motion (each ball slows at DECEL along its way), so the screen and the 3D balls on
 * the felt show the same shot.
 * Mouse: aim (the cue follows the pointer; a click locks / unlocks it); wheel or W/S: power; Z/X or the spin dial: draw
 * / follow; arrow keys: fine aim (Shift: coarse); Space: shoot; ball in hand: the cue ball follows the pointer, a click
 * puts it down (in the kitchen for the break). */
(function () {
  "use strict";
  var R = 0.0285, XL = 1.39, YL = 0.67, DECEL = 0.17, HEAD_X = -XL + 2 * XL / 4, VMIN = 0.25, VMAX = 8.6;
  var POCKETS = [[-(XL + 0.035), -(YL + 0.035)], [-(XL + 0.035), YL + 0.035], [XL + 0.035, -(YL + 0.035)], [XL + 0.035, YL + 0.035],
                 [0, -(YL + 0.045)], [0, YL + 0.045]];
  var COLORS = { 1: "#f5c414", 2: "#143cAf", 3: "#cd191e", 4: "#5f288c", 5: "#f07814", 6: "#197d3c", 7: "#78191e", 8: "#0f0f12" };
  var W = 1160, H = 600, SC = 380;                   // canvas px; px per metre
  var OX = W / 2, OY = H / 2;
  var P = {
    aim: 0, power: 0.45, spin: 0, locked: false, mouse: null, lastAimSent: 0, placing: null, shot: null, anim: null,
    canvas: null, ctx: null, built: false, v: null, me: null, act: null, emit: null, toast: null, sfx: null
  };

  function tx(x) { return OX + x * SC; }
  function ty(y) { return OY - y * SC; }
  function fromPx(px, py) { return { x: (px - OX) / SC, y: (OY - py) / SC }; }
  function speed(p) { p = Math.max(0, Math.min(1, p)); return VMIN + (VMAX - VMIN) * p * p; }

  // the server's motion: a segment { t, x, y, vx, vy } u seconds in
  function along(seg, u) {
    var vx = seg.vx || 0, vy = seg.vy || 0, s = Math.sqrt(vx * vx + vy * vy);
    if (s < 1e-12) return [seg.x, seg.y];
    var ts = s / DECEL;
    if (u > ts) u = ts;
    var k = 0.5 * DECEL * u * u / s;
    return [seg.x + vx * u - vx * k, seg.y + vy * u - vy * k];
  }
  function ballAt(shot, n, t) {
    var segs = shot.segs[String(n)] || shot.segs[n];
    if (!segs || !segs.length) return null;
    var seg = segs[0];
    for (var i = 1; i < segs.length; i++) { if (segs[i].t <= t) seg = segs[i]; else break; }
    if (seg.pocket) return { x: seg.x, y: seg.y, gone: true, pocket: seg.pocket, at: seg.t };
    var p = along(seg, t - seg.t);
    return { x: p[0], y: p[1] };
  }
  P.ballAt = ballAt;

  function myTurn(v) { return v && v.phase === "aim" && v.you && v.you.seat && v.pool && v.pool.turn === v.you.seat; }
  function balls(v) { return (v && v.pool && v.pool.balls) ? v.pool.balls : []; }
  // the cue ball put down (ball in hand) before the server's next view says so
  function placedNow(v) { return !!(P.placed && v && v.pool && v.pool.ballInHand && v.phase === "aim" && myTurn(v)); }
  function cueBall(v) {
    if (P.placing) return P.placing;
    if (placedNow(v)) return P.placed;
    var b = balls(v).filter(function (b) { return b.n === 0; })[0];
    return b && b.on ? b : null;
  }

  // ------------------------------------------------------------------ the ghost ball: where the cue ball meets first
  function firstHit(v, cb, ang) {
    var dx = Math.cos(ang), dy = Math.sin(ang), best = null, bt = 99;
    balls(v).forEach(function (b) {
      if (!b.on || b.n === 0) return;
      var ox = b.x - cb.x, oy = b.y - cb.y, proj = ox * dx + oy * dy;
      if (proj <= 0) return;
      var perp2 = ox * ox + oy * oy - proj * proj, rr = 4 * R * R;
      if (perp2 > rr) return;
      var t = proj - Math.sqrt(rr - perp2);
      if (t < bt) { bt = t; best = b; }
    });
    // the cushion line along the way, if no ball first
    var tc = 99;
    if (dx > 0) tc = Math.min(tc, (XL - R - cb.x) / dx); if (dx < 0) tc = Math.min(tc, (-XL + R - cb.x) / dx);
    if (dy > 0) tc = Math.min(tc, (YL - R - cb.y) / dy); if (dy < 0) tc = Math.min(tc, (-YL + R - cb.y) / dy);
    if (best && bt < tc) return { ball: best, t: bt, x: cb.x + dx * bt, y: cb.y + dy * bt };
    return { ball: null, t: tc, x: cb.x + dx * tc, y: cb.y + dy * tc };
  }

  // ------------------------------------------------------------------ drawing
  function drawTable(c) {
    c.clearRect(0, 0, W, H);
    // rails (wood and the gold line), the felt, the cushions
    c.fillStyle = "#3a1d10"; roundRect(c, tx(-XL) - 54, ty(YL) - 54, 2 * XL * SC + 108, 2 * YL * SC + 108, 26); c.fill();
    c.strokeStyle = "#d8b45a"; c.lineWidth = 2; roundRect(c, tx(-XL) - 46, ty(YL) - 46, 2 * XL * SC + 92, 2 * YL * SC + 92, 20); c.stroke();
    var g = c.createRadialGradient(OX, OY, 40, OX, OY, 560);
    g.addColorStop(0, "#127a52"); g.addColorStop(1, "#0b4f35");
    c.fillStyle = g; c.fillRect(tx(-XL) - 16, ty(YL) - 16, 2 * XL * SC + 32, 2 * YL * SC + 32);
    c.fillStyle = "#0d5c3e"; c.fillRect(tx(-XL), ty(YL), 2 * XL * SC, 2 * YL * SC);
    // the diamonds
    c.fillStyle = "#f2e6c4";
    for (var i = 1; i < 8; i++) { if (i === 4) continue; dia(c, tx(-XL + i * XL / 4), ty(YL) - 32); dia(c, tx(-XL + i * XL / 4), ty(-YL) + 32); }
    for (var j = 1; j < 4; j++) { dia(c, tx(-XL) - 32, ty(-YL + j * YL / 2)); dia(c, tx(XL) + 32, ty(-YL + j * YL / 2)); }
    // the head string and the foot spot
    c.strokeStyle = "rgba(255,255,255,0.18)"; c.lineWidth = 1.5; c.setLineDash([6, 8]);
    c.beginPath(); c.moveTo(tx(HEAD_X), ty(YL)); c.lineTo(tx(HEAD_X), ty(-YL)); c.stroke(); c.setLineDash([]);
    c.fillStyle = "rgba(255,255,255,0.35)"; c.beginPath(); c.arc(tx(XL / 2), ty(0), 3, 0, 7); c.fill();
    // the pockets
    POCKETS.forEach(function (pk, k) {
      c.fillStyle = "#050505"; c.beginPath(); c.arc(tx(pk[0]), ty(pk[1]), (k < 4 ? 0.068 : 0.062) * SC, 0, 7); c.fill();
      c.strokeStyle = "#8c6d26"; c.lineWidth = 3; c.stroke();
    });
  }
  function dia(c, x, y) { c.beginPath(); c.moveTo(x, y - 5); c.lineTo(x + 4, y); c.lineTo(x, y + 5); c.lineTo(x - 4, y); c.closePath(); c.fill(); }
  function roundRect(c, x, y, w, h, r) { c.beginPath(); c.moveTo(x + r, y); c.arcTo(x + w, y, x + w, y + h, r); c.arcTo(x + w, y + h, x, y + h, r); c.arcTo(x, y + h, x, y, r); c.arcTo(x, y, x + w, y, r); c.closePath(); }
  function drawBall(c, n, x, y, alpha) {
    var px = tx(x), py = ty(y), r = R * SC;
    c.globalAlpha = alpha == null ? 1 : alpha;
    c.fillStyle = "rgba(0,0,0,0.35)"; c.beginPath(); c.arc(px + 2, py + 3, r, 0, 7); c.fill();
    if (n === 0) { c.fillStyle = "#f6f4ec"; c.beginPath(); c.arc(px, py, r, 0, 7); c.fill(); }
    else {
      var col = COLORS[n <= 8 ? n : n - 8];
      if (n <= 8) { c.fillStyle = col; c.beginPath(); c.arc(px, py, r, 0, 7); c.fill(); }
      else {
        c.fillStyle = "#f6f4ec"; c.beginPath(); c.arc(px, py, r, 0, 7); c.fill();
        c.save(); c.beginPath(); c.arc(px, py, r, 0, 7); c.clip(); c.fillStyle = col; c.fillRect(px - r, py - r * 0.55, 2 * r, r * 1.1); c.restore();
      }
      c.fillStyle = "#fbfbf6"; c.beginPath(); c.arc(px, py, r * 0.48, 0, 7); c.fill();
      c.fillStyle = "#141414"; c.font = "bold " + Math.round(r * 0.72) + "px Bahnschrift, Arial"; c.textAlign = "center"; c.textBaseline = "middle";
      c.fillText(String(n), px, py + 0.5);
    }
    var hl = c.createRadialGradient(px - r * 0.35, py - r * 0.4, 1, px, py, r);
    hl.addColorStop(0, "rgba(255,255,255,0.55)"); hl.addColorStop(0.35, "rgba(255,255,255,0.0)");
    c.fillStyle = hl; c.beginPath(); c.arc(px, py, r, 0, 7); c.fill();
    c.globalAlpha = 1;
  }
  function draw() {
    var c = P.ctx, v = P.v;
    if (!c) return;
    drawTable(c);
    var now = performance.now();
    var sh = P.anim;
    if (sh) {
      var t = (now - sh.t0) / 1000;
      for (var n = 0; n <= 15; n++) {
        var p = ballAt(sh.shot, n, t);
        if (!p) continue;
        if (p.gone) {
          var f = Math.min(1, (t - p.at) / 0.25);
          if (f < 1) drawBall(c, n, p.x, p.y, 1 - f);
          if (f >= 1 && !sh.sunk[n]) { sh.sunk[n] = true; if (P.sfx) P.sfx("chip"); }
          continue;
        }
        drawBall(c, n, p.x, p.y);
      }
      if (t > sh.shot.t + 0.3) P.anim = null;
    } else {
      balls(v).forEach(function (b) { if (b.on && !(b.n === 0 && (P.placing || placedNow(v)))) drawBall(c, b.n, b.x, b.y); });
    }
    var cb = cueBall(v);
    if (P.placing && cb) drawBall(c, 0, cb.x, cb.y, P.placing.ok ? 0.95 : 0.45);
    else if (!P.anim && placedNow(v)) drawBall(c, 0, P.placed.x, P.placed.y);
    if (!P.anim && v && v.phase === "aim" && cb) {
      var mine = myTurn(v), ang = mine ? P.aim : (v.pool.aim ? v.pool.aim.angle : null);
      if (ang != null && !(mine && P.placing)) {
        var hit = firstHit(v, cb, ang);
        // the aim line and the ghost ball
        c.strokeStyle = mine ? "rgba(255,255,255,0.75)" : "rgba(255,255,255,0.35)"; c.lineWidth = 1.5; c.setLineDash([8, 6]);
        c.beginPath(); c.moveTo(tx(cb.x), ty(cb.y)); c.lineTo(tx(hit.x), ty(hit.y)); c.stroke(); c.setLineDash([]);
        c.strokeStyle = "rgba(255,255,255,0.8)"; c.lineWidth = 1.5; c.beginPath(); c.arc(tx(hit.x), ty(hit.y), R * SC, 0, 7); c.stroke();
        if (hit.ball) {
          // the object ball's way after the hit (the line of centres)
          var ox = hit.ball.x - hit.x, oy = hit.ball.y - hit.y, L = Math.sqrt(ox * ox + oy * oy) || 1;
          c.strokeStyle = "rgba(242,212,138,0.8)"; c.lineWidth = 2;
          c.beginPath(); c.moveTo(tx(hit.ball.x), ty(hit.ball.y)); c.lineTo(tx(hit.ball.x + ox / L * 0.45), ty(hit.ball.y + oy / L * 0.45)); c.stroke();
        }
        // the cue: behind the cue ball, pulled back with the power
        var pw = mine ? P.power : (v.pool.aim ? v.pool.aim.power : 0.4);
        var back = R + 0.02 + 0.06 + 0.22 * pw, dx = Math.cos(ang), dy = Math.sin(ang);
        c.strokeStyle = "#c9a26a"; c.lineWidth = 7; c.lineCap = "round";
        c.beginPath(); c.moveTo(tx(cb.x - dx * back), ty(cb.y - dy * back)); c.lineTo(tx(cb.x - dx * (back + 1.25)), ty(cb.y - dy * (back + 1.25))); c.stroke();
        c.strokeStyle = "#2a6bd0"; c.lineWidth = 7; c.beginPath(); c.moveTo(tx(cb.x - dx * back), ty(cb.y - dy * back));
        c.lineTo(tx(cb.x - dx * (back + 0.012)), ty(cb.y - dy * (back + 0.012))); c.stroke(); c.lineCap = "butt";
      }
    }
    if (P.anim || P.placing || (v && v.phase === "aim")) requestAnimationFrame(draw);
  }

  // ------------------------------------------------------------------ the panel
  function build(game) {
    game.innerHTML =
      '<div class="pool-wrap">' +
      '<div class="pool-head"><div id="pool-p1" class="pool-player"></div><div id="pool-score" class="pool-score"></div><div id="pool-p2" class="pool-player right"></div></div>' +
      '<canvas id="pool-canvas" width="' + W + '" height="' + H + '"></canvas>' +
      '<div class="pool-controls">' +
      '<div class="pool-power"><div class="pool-lbl">Power <span class="k">W</span><span class="k">S</span></div><div class="pool-bar"><div id="pool-power-fill"></div></div><div id="pool-power-txt">45%</div></div>' +
      '<div class="pool-spin"><div class="pool-lbl">Spin <span class="k">Z</span><span class="k">X</span></div><div id="pool-spin-dial" class="pool-dial"><div id="pool-spin-dot"></div></div><div id="pool-spin-txt">stun</div></div>' +
      '<button class="btn gold" data-pool="shoot" id="pool-shoot"><span class="k">Space</span> Shoot</button>' +
      '<button class="btn ghost" data-pool="lock" id="pool-lock"><span class="k">Click</span> Lock aim</button>' +
      '<button class="btn ghost" data-pool="rerack" id="pool-rerack">Rack again</button>' +
      '<button class="btn danger" data-pool="concede" id="pool-concede">Concede</button>' +
      '</div><div id="pool-last" class="pool-last"></div></div>';
    P.canvas = document.getElementById("pool-canvas");
    P.ctx = P.canvas.getContext("2d");
    P.canvas.addEventListener("mousemove", onMove);
    P.canvas.addEventListener("mousedown", onDown);
    P.canvas.addEventListener("wheel", function (e) { e.preventDefault(); setPower(P.power + (e.deltaY < 0 ? 0.03 : -0.03)); }, { passive: false });
    document.getElementById("pool-spin-dial").addEventListener("mousedown", function (e) {
      var r = e.currentTarget.getBoundingClientRect();
      setSpin(-((e.clientY - r.top) / r.height * 2 - 1));
    });
    // the buttons: one listener on #game for good (the panel is rebuilt each time the player sits down; #game stays)
    if (!game.__cpPoolClick) {
      game.__cpPoolClick = true;
      game.addEventListener("click", function (e) {
        if (!P.v || P.v.game !== "pool") return;
        var b = e.target.closest("button[data-pool]");
        if (!b || b.disabled) return;
        var a = b.getAttribute("data-pool");
        if (a === "shoot") shoot();
        else if (a === "lock") { P.locked = !P.locked; refreshControls(); }
        else if (a === "rerack") P.act("rerack");
        else if (a === "concede") { if (P.concedeArmed && performance.now() - P.concedeArmed < 3000) { P.act("concede"); P.concedeArmed = 0; } else { P.concedeArmed = performance.now(); P.toast("Press Concede again to give the game away.", "error"); } }
      });
    }
    P.built = true;
  }
  function setPower(p) { P.power = Math.max(0.02, Math.min(1, p)); refreshControls(); sendAim(); }
  function setSpin(s) { P.spin = Math.max(-1, Math.min(1, Math.round(s * 10) / 10)); refreshControls(); sendAim(); }
  function refreshControls() {
    var f = document.getElementById("pool-power-fill"); if (!f) return;
    var v = P.v, mine = myTurn(v);
    // the power and spin shown: mine on my turn; while watching, the shooter's (their last aim), else mine
    var other = !mine && v && v.pool && v.phase === "aim" && v.pool.aim;
    var pw = other ? v.pool.aim.power : P.power, sp = other ? (v.pool.aim.spin || 0) : P.spin;
    f.style.width = Math.round(pw * 100) + "%";
    document.getElementById("pool-power-txt").textContent = Math.round(pw * 100) + "% (" + speed(pw).toFixed(1) + " m/s)" + (other ? " - their cue" : "");
    document.getElementById("pool-spin-dot").style.top = (50 - sp * 40) + "%";
    document.getElementById("pool-spin-txt").textContent = sp > 0.05 ? "follow " + Math.round(sp * 100) + "%" : sp < -0.05 ? "draw " + Math.round(-sp * 100) + "%" : "stun";
    document.getElementById("pool-shoot").disabled = !mine || !!P.placing && !P.placing.ok;
    document.getElementById("pool-lock").innerHTML = '<span class="k">Click</span> ' + (P.locked ? "Unlock aim" : "Lock aim");
    document.getElementById("pool-rerack").classList.toggle("hidden", !(v && v.pool && v.pool.practice));
    document.getElementById("pool-concede").classList.toggle("hidden", !(v && v.pool && !v.pool.practice && mine));
  }
  function sendAim() {
    var v = P.v;
    if (!myTurn(v)) return;
    P.emit("aim", { angle: P.aim, power: P.power, spin: P.spin, table: v.id });          // the 3D cue in this game
    // the server (and so the other player) at most 4 times a second -- and always the last aim, once the mouse rests
    var wait = 250 - (performance.now() - P.lastAimSent);
    if (wait <= 0) flushAim();
    else if (!P.aimTimer) P.aimTimer = setTimeout(function () { P.aimTimer = 0; if (myTurn(P.v)) flushAim(); }, wait);
  }
  function flushAim() { P.lastAimSent = performance.now(); P.act("aim", { angle: P.aim, power: P.power, spin: P.spin }); }
  function onMove(e) {
    var r = P.canvas.getBoundingClientRect();
    var m = fromPx((e.clientX - r.left) * W / r.width, (e.clientY - r.top) * H / r.height);
    P.mouse = m;
    var v = P.v;
    if (!myTurn(v)) return;
    if (P.placing) {
      P.placing.x = Math.max(-XL + R, Math.min(v.pool.kitchen ? HEAD_X : XL - R, m.x));
      P.placing.y = Math.max(-YL + R, Math.min(YL - R, m.y));
      P.placing.ok = placeOk(v, P.placing.x, P.placing.y);
      requestAnimationFrame(draw);
      return;
    }
    if (P.locked) return;
    var cb = cueBall(v);
    if (!cb) return;
    P.aim = Math.atan2(m.y - cb.y, m.x - cb.x);
    sendAim();
    requestAnimationFrame(draw);
  }
  function onDown(e) {
    if (e.button !== 0) return;
    var v = P.v;
    if (!myTurn(v)) return;
    if (P.placing) {
      if (!P.placing.ok) { P.toast("The cue ball cannot go there.", "error"); return; }
      P.act("place", { x: P.placing.x, y: P.placing.y });
      P.placed = { x: P.placing.x, y: P.placing.y };
      P.placing = null;
      refreshControls();
      requestAnimationFrame(draw);
      return;
    }
    P.locked = !P.locked;
    refreshControls();
  }
  function placeOk(v, x, y) {
    if (v.pool.kitchen && x > HEAD_X) return false;
    for (var i = 0; i < balls(v).length; i++) {
      var b = balls(v)[i];
      if (b.on && b.n !== 0 && (b.x - x) * (b.x - x) + (b.y - y) * (b.y - y) < (2 * R + 0.003) * (2 * R + 0.003)) return false;
    }
    for (var k = 0; k < POCKETS.length; k++) {
      var pk = POCKETS[k], rr = (k < 4 ? 0.072 : 0.066) + R;
      if ((pk[0] - x) * (pk[0] - x) + (pk[1] - y) * (pk[1] - y) < rr * rr) return false;
    }
    return true;
  }
  function shoot() {
    var v = P.v;
    if (!myTurn(v)) return;
    if (P.placing) { P.toast("Put the cue ball down first (click).", "error"); return; }
    var args = { angle: P.aim, power: P.power, spin: P.spin };
    if (v.pool.ballInHand && P.placed) { args.x = P.placed.x; args.y = P.placed.y; }
    P.act("shoot", args);
    if (P.sfx) P.sfx("chip");
  }

  // ------------------------------------------------------------------ the state
  function render(v, api) {
    P.act = api.act; P.emit = api.emit; P.toast = api.toast; P.sfx = api.sfx;
    var game = document.getElementById("game");
    if (!P.built || !document.getElementById("pool-canvas")) { P.built = false; build(game); }
    var prev = P.v;
    P.v = v;
    var pool = v.pool || {};
    // a new shot: replay it from where the server is in it now
    if (pool.shot && (!P.shot || P.shot.id !== pool.shot.id)) {
      P.shot = pool.shot;
      P.anim = { shot: pool.shot, t0: performance.now() - (pool.shot.elapsed || 0), sunk: {} };
      P.placing = null; P.placed = null; P.locked = false;
    }
    // my turn with the cue ball in hand: it follows the pointer until placed
    var mine = myTurn(v);
    var turnKey = v.id + ":" + (pool.turn || 0) + ":" + v.phase + ":" + (pool.ballInHand ? 1 : 0) + ":" + ((prev && prev.pool && prev.pool.shot) ? prev.pool.shot.id : "");
    if (mine && pool.ballInHand && P.turnKey !== turnKey) {
      var cb = balls(v).filter(function (b) { return b.n === 0; })[0];
      var sx = cb && cb.on ? cb.x : (pool.kitchen ? HEAD_X - 0.25 : 0), sy = cb && cb.on ? cb.y : 0;
      P.placing = { x: sx, y: sy, ok: placeOk(v, sx, sy) };
      P.placed = null;
    }
    if (!mine) P.placing = null;
    if (mine && P.turnKey !== turnKey) {
      P.locked = false;
      if (P.sfx) P.sfx("tick");
    }
    P.turnKey = turnKey;
    // the heads: who plays, their group and what is left; the score
    var names = (v.seats || []).map(function (s) { return s && !s.empty ? s.name : null; });
    var grp = pool.groups || [false, false], left = pool.left || {};
    [1, 2].forEach(function (k) {
      var el = document.getElementById("pool-p" + k);
      if (!el) return;
      var g = grp[k - 1], nm = names[k - 1];
      el.className = "pool-player" + (k === 2 ? " right" : "") + (pool.turn === k && v.phase === "aim" ? " turn" : "");
      el.innerHTML = nm ? ('<div class="pp-name">' + esc(nm) + (v.you && v.you.seat === k ? " (you)" : "") + '</div><div class="pp-group">' +
        (g ? (g === "solids" ? "Solids 1-7" : "Stripes 9-15") + " &middot; " + left[g] + " left" : (pool.practice ? "practice" : "open table")) + "</div>")
        : '<div class="pp-name muted">' + (k === 2 && pool.practice ? "Free cue: step up to play" : "-") + "</div>";
    });
    var sc = document.getElementById("pool-score");
    if (sc) sc.innerHTML = pool.practice ? "Practice" : (pool.wins ? pool.wins[0] + " &ndash; " + pool.wins[1] : "");
    var last = document.getElementById("pool-last");
    if (last) last.textContent = pool.last || (pool.isBreak ? "The break: place the cue ball in the kitchen (left of the line) and break." : "");
    if (pool.winner && (!prev || prev.phase !== "over") && v.phase === "over" && api.banner) {
      if (v.you && v.you.seat === pool.winner) api.banner("You win", pool.last || "", ""); else api.banner("Game over", pool.last || "", "lose");
    }
    refreshControls();
    requestAnimationFrame(draw);
  }
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }

  function key(k, e) {
    var v = P.v;
    if (!v || v.game !== "pool") return false;
    if (k === " " || k === "spacebar") { e.preventDefault(); shoot(); return true; }
    if (k === "w" || k === "arrowup") { setPower(P.power + 0.05); return true; }
    if (k === "s" || k === "arrowdown") { setPower(P.power - 0.05); return true; }
    if (k === "x") { setSpin(P.spin + 0.2); return true; }
    if (k === "z") { setSpin(P.spin - 0.2); return true; }
    if (k === "arrowleft" || k === "arrowright" || k === "a" || k === "d") {
      if (!myTurn(v)) return true;
      var step = (e.shiftKey ? 1.0 : 0.1) * Math.PI / 180;
      P.aim += (k === "arrowleft" || k === "a") ? step : -step;
      P.locked = true;
      sendAim(); refreshControls(); requestAnimationFrame(draw);
      return true;
    }
    if (k === "l") { P.locked = !P.locked; refreshControls(); return true; }
    return false;
  }

  window.CPPool = { render: render, key: key, P: P, along: along, firstHit: firstHit, placeOk: placeOk, speed: speed };
})();
