/* Crystal Palace: the palace's music on a player's page (r36). client/music.lua says what to play where the player
 * stands ("music:play": a YouTube video or playlist, the moment it was set and the server's time now, the volume), and this
 * page plays it with YouTube's own player, hidden: a video in step with the server's clock (looping from when it was
 * set), every change faded in and out. The staff's panel ("panel:open") is drawn here too: the palace, each floor and
 * each sector -- a link, silence, clear, the volume -- and every button only ASKS the server ("music:set").
 *
 * r36.2 (0.31.1): the page is made with Open77's "media" policy (client/music.lua) -- under the default "strict" one the
 * browser refused YouTube's player script and its frame, so nothing ever played; anything the page's policy refuses is
 * now logged ("the page's policy refused ..."). The player is YouTube's minimum size (200 px), is told the page's origin,
 * is asked again to play when it sits unstarted (a watchdog, as the TV room's page), and says every minute it plays. */
(function () {
  "use strict";
  var O = window.Open77;
  var $ = function (id) { return document.getElementById(id); };
  function emit(ev, p) { try { if (O && O.emit) O.emit(ev, p || {}); } catch (e) { /* no bridge: a browser */ } }
  function log(t) { emit("music:log", { text: String(t).slice(0, 200) }); }
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }

  // ------------------------------------------------------------------ the player
  var M = { api: false, loading: false, player: null, ready: false, want: null, cur: null, vol: 0, target: 0, fade: null,
            synced: false, startedAt: 0 };
  var STATES = { "-1": "unstarted", 0: "ended", 1: "playing", 2: "paused", 3: "buffering", 5: "cued" };
  var ERRORS = { 2: "a bad video id", 5: "this player cannot play it", 100: "the video is gone or private",
                 101: "its owner does not allow it to be played on other sites", 150: "its owner does not allow it to be played on other sites" };

  // what the page's own policy refuses never reaches the network: said here, with what and which rule
  var refusedSeen = {};
  document.addEventListener("securitypolicyviolation", function (e) {
    var key = (e.violatedDirective || "?") + " " + (e.blockedURI || "?");
    if (refusedSeen[key]) return;
    refusedSeen[key] = true;
    log("the page's policy refused " + (e.blockedURI || "?") + " (" + (e.violatedDirective || "?") + ")");
  });

  // the page's own origin (Open77 serves a resource's page from an https origin of its own), for YouTube's player
  function pageOrigin() {
    var o = window.location && window.location.origin;
    return o && o !== "null" && /^https?:/.test(o) ? o : null;
  }

  function loadApi() {
    if (M.api || M.loading) return;
    M.loading = true;
    log("loading YouTube's player (the page at " + (pageOrigin() || String(window.location && window.location.protocol)) + ")");
    var giveUp = setTimeout(function () {
      if (M.api) return;
      M.loading = false;
      emit("music:state", { state: "error", code: "api_timeout", why: "YouTube's player did not load within 20 s (the page's policy, or no network)" });
    }, 20000);
    window.onYouTubeIframeAPIReady = function () { clearTimeout(giveUp); M.api = true; log("YouTube's player API is ready"); makePlayer(); };
    var s = document.createElement("script");
    s.src = "https://www.youtube.com/iframe_api";
    s.onerror = function () {
      clearTimeout(giveUp);
      M.loading = false;
      emit("music:state", { state: "error", code: "api", why: "YouTube's player could not be loaded (the page's policy, or no network)" });
    };
    document.head.appendChild(s);
  }
  function makePlayer() {
    if (M.player) return;
    var vars = { autoplay: 1, controls: 0, disablekb: 1, enablejsapi: 1, fs: 0, modestbranding: 1, playsinline: 1, rel: 0 };
    if (pageOrigin()) vars.origin = pageOrigin();
    M.player = new window.YT.Player("yt", {
      width: "356", height: "200",
      playerVars: vars,
      events: {
        onReady: function () {
          M.ready = true;
          var f = safe(function () { return M.player.getIframe(); });
          log("YouTube's player is ready" + (f && f.getAttribute ? " (its frame allows: " + (f.getAttribute("allow") || "nothing named") + ")" : ""));
          if (M.want) start(M.want);
        },
        onStateChange: function (e) {
          var st = STATES[e.data] || String(e.data);
          var w = M.cur;
          M.state = st;
          emit("music:state", { state: st, video: w && w.video, list: w && w.list, at: safe(function () { return M.player.getCurrentTime(); }) });
          if (e.data === 1 && w && w.video && !w.list && !M.synced) sync(w);
          if (e.data === 0 && w && w.video && !w.list) { M.player.seekTo(0, true); M.player.playVideo(); }    // a video loops
        },
        onError: function (e) {
          var w = M.cur || {};
          M.state = "error";
          emit("music:state", { state: "error", code: e.data, why: ERRORS[e.data] || "YouTube error", video: w.video, list: w.list });
        }
      }
    });
  }

  // a player that sits unstarted (or cued, or paused by itself) is asked again to play -- for a while, then left: its
  // error, if any, has been reported; and while it plays, a line a minute with where it is and how loud
  function watch(w) {
    clearInterval(M.watchdog);
    var tries = 0;
    M.watchdog = setInterval(function () {
      if (M.cur !== w || !M.player || !M.ready) { clearInterval(M.watchdog); M.watchdog = null; return; }
      var code = safe(function () { return M.player.getPlayerState(); });
      var st = STATES[String(code)] || String(code);
      if (st === "playing" || st === "buffering") return;
      if (M.state === "error" || st === "error") { clearInterval(M.watchdog); M.watchdog = null; return; }
      tries += 1;
      if (tries > 8) {
        log("the player is still " + st + " after " + (tries - 1) + " asks to play " + (w.list ? "the playlist " + w.list : "the video " + w.video) + ": left as it is");
        clearInterval(M.watchdog);
        M.watchdog = null;
        return;
      }
      log("the player is " + st + ": asked it to play (" + tries + ")");
      safe(function () { M.player.playVideo(); });
    }, 2500);
  }
  setInterval(function () {
    if (!M.cur || !M.player || !M.ready || M.state !== "playing") return;
    var t = safe(function () { return M.player.getCurrentTime(); });
    var muted = safe(function () { return M.player.isMuted(); });
    var vol = safe(function () { return M.player.getVolume(); });
    log("playing " + (M.cur.list ? "the playlist " + M.cur.list : "the video " + M.cur.video) + " at " + (t == null ? "?" : Math.round(t)) +
      " s, its volume " + (vol == null ? "?" : vol) + (muted ? " (muted)" : ""));
  }, 60000);
  function safe(f) { try { return f(); } catch (e) { return null; } }

  // where in a video the palace is now: it loops from the moment it was set (the server's clock)
  function sync(w) {
    var dur = safe(function () { return M.player.getDuration(); }) || 0;
    if (!w.since || !w.now || dur < 2) return;
    var elapsed = (w.now + (Date.now() - w.recvAt) - w.since) / 1000;
    var at = ((elapsed % dur) + dur) % dur;
    M.synced = true;
    if (Math.abs((safe(function () { return M.player.getCurrentTime(); }) || 0) - at) > 2) M.player.seekTo(at, true);
  }

  function setVol(v) {
    M.vol = v;
    if (M.player && M.ready) safe(function () { M.player.setVolume(Math.round(v)); if (v > 0) M.player.unMute(); });
  }
  function fadeTo(target, ms, then) {
    clearInterval(M.fade);
    M.target = target;
    var from = M.vol, t0 = Date.now();
    ms = Math.max(0, ms || 0);
    if (ms === 0) { setVol(target); if (then) then(); return; }
    M.fade = setInterval(function () {
      var k = Math.min(1, (Date.now() - t0) / ms);
      setVol(from + (target - from) * k);
      if (k >= 1) { clearInterval(M.fade); M.fade = null; if (then) then(); }
    }, 50);
  }

  function start(w) {
    M.cur = w;
    M.synced = false;
    M.state = null;
    setVol(0);
    if (w.list) {
      M.player.loadPlaylist({ list: w.list, listType: "playlist", index: 0, startSeconds: 0 });
      safe(function () { M.player.setLoop(true); });
    } else {
      M.player.loadVideoById({ videoId: w.video, startSeconds: 0 });
    }
    safe(function () { M.player.unMute(); });
    fadeTo(w.volume, w.fadeMs || 1200);
    watch(w);
  }

  function play(m) {
    var w = { video: m.video, list: m.list, since: m.since, now: m.now, volume: Math.max(0, Math.min(100, Number(m.volume) || 0)),
              fadeMs: m.fadeMs, recvAt: Date.now() };
    M.want = w;
    loadApi();
    if (!M.ready) return;
    if (M.cur && (M.cur.video || M.cur.list) && M.vol > 0) {
      fadeTo(0, (w.fadeMs || 1200) / 2, function () { if (M.want === w) start(w); });       // the old one out, the new in
    } else {
      start(w);
    }
  }

  var handlers = {
    "music:play": play,
    "music:volume": function (m) { if (M.want) M.want.volume = Number(m.volume) || 0; if (M.cur) fadeTo(Number(m.volume) || 0, 600); },
    "music:stop": function (m) {
      M.want = null;
      fadeTo(0, (m && m.fadeMs) || 1200, function () { if (!M.want && M.player && M.ready) { safe(function () { M.player.stopVideo(); }); M.cur = null; } });
    },
    "panel:open": openPanel,
    "panel:result": result,
    "panel:close": function () { closePanel(true); }
  };

  // ------------------------------------------------------------------ the staff's panel
  var P = { data: null, sel: "all", place: null, filter: "" };

  function settingOf(scope) {
    var d = P.data;
    if (!d) return null;
    if (scope === "all") return d.all || null;
    var k = scope.split(":"), kind = k[0], id = k.slice(1).join(":");
    if (kind === "floor") return (d.floorSet || {})[id] || null;
    if (kind === "sector") return (d.sectorSet || {})[id] || null;
    return null;
  }
  function badge(v) {
    if (!v) return '<span class="s">inherits</span>';
    if (!v.on) return '<span class="s off">silent</span>';
    return '<span class="s on">' + (v.list ? "playlist" : "video") + " " + esc(v.volume) + "%</span>";
  }
  function nameOf(scope) {
    var d = P.data;
    if (scope === "all") return "The whole palace";
    var k = scope.split(":"), kind = k[0], id = k.slice(1).join(":");
    var list = kind === "floor" ? d.floors : d.sectors;
    for (var i = 0; i < list.length; i++) if (list[i].id === id) return (kind === "sector" ? id + " " : "") + list[i].name;
    return scope;
  }
  function renderList() {
    var d = P.data, f = P.filter.toLowerCase();
    var here = P.place || {};
    var html = "";
    function row(scope, label, v, tag) {
      if (f && label.toLowerCase().indexOf(f) < 0) return "";
      return '<div class="row' + (P.sel === scope ? " sel" : "") + '" data-scope="' + esc(scope) + '"><span class="n">' + esc(label) +
        (tag ? ' <span class="here">' + tag + "</span>" : "") + "</span>" + badge(v) + "</div>";
    }
    html += '<div class="grp">THE PALACE</div>' + row("all", "The whole palace", d.all);
    html += '<div class="grp">FLOORS</div>';
    (d.floors || []).forEach(function (fl) { html += row("floor:" + fl.id, fl.name, (d.floorSet || {})[fl.id], here.floor === fl.id ? "you are here" : ""); });
    html += '<div class="grp">SECTORS</div>';
    (d.sectors || []).forEach(function (s) { html += row("sector:" + s.id, s.id + "  " + s.name, (d.sectorSet || {})[s.id], here.sector === s.id ? "you are here" : ""); });
    $("list").innerHTML = html;
  }
  function renderDetail() {
    var v = settingOf(P.sel);
    $("where").textContent = nameOf(P.sel);
    var txt;
    if (!v) txt = "Nothing of its own: it plays what the wider setting plays" + (P.sel === "all" ? " (nothing: the palace is quiet)." : ".");
    else if (!v.on) txt = "<b>Silent</b> here (set by " + esc(v.by) + ").";
    else txt = "Playing <b>" + (v.list ? "the playlist " + esc(v.list) : "the video " + esc(v.video)) + "</b> at <b>" + esc(v.volume) +
      "%</b> (set by " + esc(v.by) + ").";
    $("now").innerHTML = txt;
    $("vol").value = v ? v.volume : (P.data.defaultVolume || 35);
    $("vol-v").textContent = $("vol").value + "%";
  }
  function openPanel(m) {
    P.data = m.panel || { floors: [], sectors: [] };
    P.place = m.place || null;
    if (P.place && P.place.sector && !(P.data.sectorSet || {})[P.place.sector] && P.place.floor) P.sel = "floor:" + P.place.floor;
    $("panel").className = "open";
    $("status").textContent = "";
    renderList();
    renderDetail();
    setTimeout(function () { $("link").focus(); }, 50);
  }
  function closePanel(quiet) {
    $("panel").className = "";
    if (!quiet) emit("music:close", {});
  }
  function result(m) {
    if (m.panel) P.data = m.panel;
    var s = $("status");
    s.className = "status " + (m.ok ? "ok" : "bad");
    s.textContent = m.ok ? "Done: " + (m.text || "") : "Not done: " + (m.why || "?");
    renderList();
    renderDetail();
  }
  function ask(action, extra) {
    var p = { scope: P.sel, action: action };
    for (var k in extra || {}) p[k] = extra[k];
    $("status").className = "status";
    $("status").textContent = "Asking the server...";
    emit("music:set", p);
  }
  $("list").addEventListener("click", function (e) {
    var r = e.target.closest(".row");
    if (!r) return;
    P.sel = r.getAttribute("data-scope");
    renderList();
    renderDetail();
  });
  $("search").addEventListener("input", function () { P.filter = $("search").value || ""; renderList(); });
  $("b-play").addEventListener("click", function () {
    var link = ($("link").value || "").trim();
    if (!link) { $("status").className = "status bad"; $("status").textContent = "Paste a YouTube link first."; return; }
    ask("play", { link: link });
  });
  $("b-stop").addEventListener("click", function () { ask("stop"); });
  $("b-clear").addEventListener("click", function () { ask("clear"); });
  $("vol").addEventListener("input", function () { $("vol-v").textContent = $("vol").value + "%"; });
  $("b-vol").addEventListener("click", function () { ask("volume", { volume: Number($("vol").value) }); });
  $("close").addEventListener("click", function () { closePanel(false); });
  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape" && $("panel").className === "open") { e.preventDefault(); closePanel(false); }
    if (e.key === "Enter" && document.activeElement === $("link")) { e.preventDefault(); $("b-play").click(); }
  });

  if (O && O.on) {
    Object.keys(handlers).forEach(function (ev) {
      O.on(ev, function (payload) { try { handlers[ev](payload || {}); } catch (e) { log(ev + ": " + (e && e.message ? e.message : e)); } });
    });
  }
  window.PalaceMusic = { M: M, P: P, handlers: handlers };
  if (O && O.ready) O.ready();
  emit("music:hello", {});
})();
