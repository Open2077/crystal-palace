/* Crystal Palace: the palace's music on a player's page (r36). client/music.lua says what to play where the player
 * stands ("music:play": a YouTube video or playlist, the moment it was set and the server's time now, the volume), and this
 * page plays it with YouTube's own player, hidden: a video in step with the server's clock (looping from when it was
 * set), every change faded in and out. The staff's panel ("panel:open") is drawn here too: the palace, each floor and
 * each sector -- a link, silence, clear, the volume -- and every button only ASKS the server ("music:set").
 *
 * r36.2 (0.31.1): the page is made with Open77's "media" policy (client/music.lua) -- under the default "strict" one the
 * browser refused YouTube's player script and its frame, so nothing ever played; anything the page's policy refuses is
 * now logged ("the page's policy refused ..."). The player is YouTube's minimum size (200 px), is told the page's origin,
 * is asked again to play when it sits unstarted (a watchdog, as the TV room's page), and says every minute it plays.
 *
 * r36.4 (0.31.3): the owner's game played the staff's video (a 4 h 20 min mix) from its start, went to the palace's
 * place in it (2 h 43 min: seekTo) -- and YouTube gave up there 20 s later, error 5, every time, so the palace stayed
 * silent. Now the palace's place is reached by loading the video there (loadVideoById, startSeconds; the length of a
 * video already seen is kept, so a second visit loads there at once), and a video that will not play is brought back
 * instead of left silent: an error YouTube can get over (5, not "gone" or "not allowed here") or a load still buffering
 * or unstarted 10 s after it was asked for loads it again -- from its start when the palace's place failed (then not in
 * step with the others, and said so), else a few seconds on from where it stopped -- up to 3 times in 10 minutes; then
 * the error goes to the game as before. Each recovery is logged, with why. And an error stops the watchdog's asks.
 *
 * r36.5 (0.31.4): the owner: tracks "freeze and play" and are not played through. A buffering is not called stuck while
 * the video still moves on, and a load not playing gets 30 s (r36.4: 10 s -- a long mix's place can take that long), so
 * the page no longer jumps on by itself where YouTube would have caught up; each stall (playing -> buffering -> playing)
 * is said with how long it lasted and where; every 30 s while it plays: where it is, how much is buffered ahead, the
 * quality, and the stalls of the last minute (the page is painted 30 times a second now: client/music.lua). The volume
 * no longer calls unMute on every step of a fade (only when muted). And a video seen for the first time (its length not
 * known yet: loaded from its start to learn it, then loaded again at the palace's place) is silent until it plays at
 * the palace's place: its first seconds and the jump (a freeze, then the music again elsewhere) are no longer heard --
 * 10 s at most, then heard from where it is.
 *
 * r37.1 (0.33.0): the deck. The game's "music:play" carries the playlist's track (index, from 0) and whether the song
 * loops (a lone video with nothing queued) or plays once; a playlist is loaded at the server's track and at the server's
 * place in it (in step, as a video), and a song that plays once is not looped. The page says what it learns -- the
 * song's length, a playlist's tracks, a song's end -- as "music:track" (the game passes it to the server, which moves
 * the place on), and a song the game says again that already plays here at its place (the next track the player
 * reached by itself, a looping video's start moved) is left playing, not loaded again. The staff's panel has the deck:
 * Play now, Add to queue, Back, Skip, the queue (each link can be taken out) and Empty the queue -- every button only
 * ASKS the server ("music:set").
 *
 * r37.2 (0.34.0): a place's song can be a link to a sound or film file (an mp3, an mp4...: server/music.lua). The page
 * plays it itself, on a media element beside YouTube's player, in step with the server's clock as a video is: loaded,
 * taken to the palace's place in it (silent until there), looping when it is the place's lone song. This page's browser
 * decodes an mp3 (and Ogg, Opus, WAV, FLAC, WebM) but not an mp4's AAC or H.264: a file the element cannot decode goes
 * to the game's own decoder -- the page's host answers /op77/media/probe (what the file is, how long it is) and
 * /op77/media/stream (the file as WebM from a given second), so the palace's place is reached by loading the stream from
 * there. A file that cannot be played at all (the decoder not set up on this PC, a link that is not a sound or film)
 * goes to the game as YouTube's errors do; a file that stalls is loaded again where it stopped (3 times in 10 minutes).
 * Its length and its end, what plays and where (its name: the file's) go to the game as a video's. */
(function () {
  "use strict";
  var O = window.Open77;
  var $ = function (id) { return document.getElementById(id); };
  function emit(ev, p) { try { if (O && O.emit) O.emit(ev, p || {}); } catch (e) { /* no bridge: a browser */ } }
  function log(t) { emit("music:log", { text: String(t).slice(0, 200) }); }
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }

  // ------------------------------------------------------------------ the player
  var M = { api: false, loading: false, player: null, ready: false, want: null, cur: null, vol: 0, target: 0, fade: null,
            synced: false, startedAt: 0, erred: false, durs: {},
            stallMs: 30000,      // r36.5: a load not playing (or a buffering with no progress) this long is tried again
            quietMaxMs: 10000,   // r36.5: a first video silent until in step with the palace -- this long at most
            stalls: [] };        // r36.5: the stalls' ends and lengths, for the 30 s status line
  var STATES = { "-1": "unstarted", 0: "ended", 1: "playing", 2: "paused", 3: "buffering", 5: "cued" };
  var ERRORS = { 2: "a bad video id", 5: "this player cannot play it", 100: "the video is gone or private",
                 101: "its owner does not allow it to be played on other sites", 150: "its owner does not allow it to be played on other sites" };
  // r36.4: what no second try can change (a bad id, gone, not allowed here); anything else is tried again
  var FOR_GOOD = { 2: true, 100: true, 101: true, 150: true, 153: true };
  var RECOVER_MAX = 3, RECOVER_WINDOW_MS = 600000;
  var AHEAD_S = 5;                 // a video brought back after it stopped: from this far past where it stopped

  // "2 h 43 min 10 s", "4 min 05 s", "12 s"
  function clock(s) {
    s = Math.max(0, Math.round(Number(s) || 0));
    var h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60), x = s % 60;
    if (h) return h + " h " + (m < 10 ? "0" : "") + m + " min " + (x < 10 ? "0" : "") + x + " s";
    if (m) return m + " min " + (x < 10 ? "0" : "") + x + " s";
    return x + " s";
  }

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
          // r40 (the owner: "the music player is not stopping now with error saying youtube will not play that playlist"):
          // YouTube playing with nothing set here -- a playlist moving on to its next track by itself after an error, after
          // the stop had stopped it -- is stopped again, and said
          if ((e.data === 1 || e.data === 3) && !M.cur && !(M.want && !M.want.url)) {
            safe(function () { M.player.stopVideo(); });
            log("YouTube " + st + " with nothing set here (a playlist moving on by itself after it was stopped): stopped again");
            return;
          }
          var w = M.cur;
          var prev = M.state;
          M.state = st;
          var at = safe(function () { return M.player.getCurrentTime(); });
          emit("music:state", { state: st, video: w && w.video, list: w && w.list, at: at });
          setTimeout(function () { if (M.now) M.now("state"); }, 0);        // r37: the booth's screens follow at once
          if (w) {
            if (e.data === 3) { if (!w.bufferingAt) w.bufferingAt = Date.now(); } else w.bufferingAt = 0;
            // r36.5: a stall -- playing, then buffering, then playing again -- timed and said
            if (e.data === 3 && prev === "playing" && !w.loadAt) { w.stallFrom = Date.now(); w.stallPos = at; }
            if (e.data === 1 && w.stallFrom) {
              var ms = Date.now() - w.stallFrom;
              w.stallFrom = 0;
              M.stalls.push({ t: Date.now(), ms: ms });
              while (M.stalls.length && Date.now() - M.stalls[0].t > 60000) M.stalls.shift();
              if (ms >= 300) log("a stall: " + (ms / 1000).toFixed(1) + " s at " + clock(w.stallPos) + " (" + M.stalls.length + " in the last minute)");
            }
            if (e.data === 1) {
              w.lastGood = at;
              if (w.loadAt) {
                log((w.loading === "sync" ? "in step with the palace: " : "playing again: ") + "at " + clock(at) +
                  ", " + ((Date.now() - w.loadAt) / 1000).toFixed(1) + " s after the load");
                w.loadAt = 0;
                w.loading = null;
              }
            }
          }
          if (e.data === 1 && w && w.video && !w.list && !M.synced) sync(w);
          if (e.data === 1 && w && w.list) {                  // r37.1: the playlist's track: its length, the playlist's tracks
            var pidx = safe(function () { return M.player.getPlaylistIndex(); });
            var plist = safe(function () { return M.player.getPlaylist(); });
            if (plist && plist.length && (w.index || 0) >= plist.length && !w.pastEnd) {
              w.pastEnd = true;
              log("the playlist has " + plist.length + " track(s): track " + ((w.index || 0) + 1) + " is past its last");
              track(w, true);
            } else if (pidx === (w.index || 0)) track(w, false);
          }
          // r36.5: silent until in step: heard once it plays at the palace's place (or its sync load gave way to another)
          if (e.data === 1 && w && w.quiet && !(w.loadAt && w.loading === "sync")) unquiet(w, null);
          if (e.data === 0 && w && w.video && !w.list && w.loop !== false) { M.player.seekTo(0, true); M.player.playVideo(); }    // a video loops
          if (e.data === 0 && w && (w.list || w.loop === false)) track(w, true);      // r37.1: a song played once ended
        },
        onError: function (e) {
          var w = M.cur || {};
          var code = e.data;
          if (w.video && !w.list && !FOR_GOOD[code] && canRecover(w)) {
            recover(w, "YouTube error " + code + " (" + (ERRORS[code] || "YouTube error") + ")");
            return;
          }
          M.erred = true;
          M.state = "error";
          emit("music:state", { state: "error", code: code, why: ERRORS[code] || "YouTube error", video: w.video, list: w.list });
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
      if (M.erred) { clearInterval(M.watchdog); M.watchdog = null; return; }       // r36.4: said once, not asked again
      var code = safe(function () { return M.player.getPlayerState(); });
      var st = STATES[String(code)] || String(code);
      // r36.4: a load that does not reach "playing", or a buffering that does not end, is tried again -- r36.5: only a
      // buffering with no progress (the video not moving on) for M.stallMs, and a load after M.stallMs (30 s)
      var now = Date.now();
      if (w.quiet && now - (w.quietAt || now) > M.quietMaxMs) {
        unquiet(w, "not in step with the palace " + Math.round(M.quietMaxMs / 1000) + " s after it was asked for: heard from where it is");
      }
      var ct = safe(function () { return M.player.getCurrentTime(); });
      if (ct != null && (w.progAt == null || Math.abs(ct - w.progAt) > 0.25)) { w.progAt = ct; w.progT = now; }
      if (w.video && !w.list && canRecover(w)) {
        if (w.loadAt && st !== "playing" && now - w.loadAt > M.stallMs) {
          recover(w, "still " + st + " " + Math.round((now - w.loadAt) / 1000) + " s after the load at " + clock(w.loadFrom));
          return;
        }
        if (!w.loadAt && st === "buffering" && w.bufferingAt && now - w.bufferingAt > M.stallMs &&
            w.progT && now - w.progT > M.stallMs) {
          recover(w, "buffering for " + Math.round((now - w.bufferingAt) / 1000) + " s, not moving on");
          return;
        }
      }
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
  // r36.5: every 30 s while it plays: where, how much buffered ahead, the quality, the volume, the last minute's stalls
  M.status = function () {
    if (F.cur) return fileStatus();                                    // r37.2: a file plays
    if (!M.cur || !M.player || !M.ready || M.state !== "playing") return null;
    var t = safe(function () { return M.player.getCurrentTime(); });
    var dur = safe(function () { return M.player.getDuration(); }) || 0;
    var frac = safe(function () { return M.player.getVideoLoadedFraction(); });
    var q = safe(function () { return M.player.getPlaybackQuality(); });
    var muted = safe(function () { return M.player.isMuted(); });
    var vol = safe(function () { return M.player.getVolume(); });
    while (M.stalls.length && Date.now() - M.stalls[0].t > 60000) M.stalls.shift();
    var stallMs = 0;
    M.stalls.forEach(function (x) { stallMs += x.ms; });
    var ahead = (frac != null && dur > 0 && t != null) ? Math.max(0, frac * dur - t) : null;
    var line = "playing " + (M.cur.list ? "the playlist " + M.cur.list + (safe(function () { return " (track " + (M.player.getPlaylistIndex() + 1) + ")"; }) || "") :
      "the video " + M.cur.video) + " at " + (t == null ? "?" : clock(t)) + (dur ? " of " + clock(dur) : "") +
      ", " + (ahead == null ? "?" : Math.round(ahead)) + " s buffered ahead, quality " + (q || "?") +
      ", its volume " + (vol == null ? "?" : vol) + (muted ? " (muted)" : "") +
      "; " + M.stalls.length + " stall(s) in the last minute" + (M.stalls.length ? " (" + (stallMs / 1000).toFixed(1) + " s in all)" : "");
    log(line);
    return line;
  };
  setInterval(function () { M.status(); }, 30000);

  // r37: what plays, for the DJ booth's screens (client/djbooth.lua through client/music.lua): the title and the channel
  // YouTube gives, where it is and how long it is, the playlist's track -- on every change of state and every 2 s while it
  // plays (never more often, never when nothing changed but the time)
  M.nowSent = null;
  M.now = function (why) {
    if (F.cur) { fileNow(why); return; }                              // r37.2: a file plays
    if (!M.player || !M.ready) return;
    var d = safe(function () { return M.player.getVideoData(); }) || {};
    var w = M.cur || {};
    var m = { state: M.state || "", title: String(d.title || "").slice(0, 140), author: String(d.author || "").slice(0, 80),
              video: String(d.video_id || w.video || "").slice(0, 16), list: w.list || null,
              at: Math.round((safe(function () { return M.player.getCurrentTime(); }) || 0) * 10) / 10,
              dur: Math.round((safe(function () { return M.player.getDuration(); }) || 0) * 10) / 10,
              track: w.list ? (safe(function () { return M.player.getPlaylistIndex(); }) || 0) + 1 : null,
              count: w.list ? ((safe(function () { return M.player.getPlaylist(); }) || []).length || null) : null,
              index: w.list ? (w.index || 0) : null,
              quiet: !!w.quiet, why: why || "" };
    var key = m.state + "|" + m.title + "|" + m.video + "|" + m.track + "|" + m.dur;
    if (why === "tick" && M.nowSent === key && m.state !== "playing") return;
    M.nowSent = key;
    emit("music:now", m);
  };
  setInterval(function () { if (M.cur || F.cur) M.now("tick"); }, 2000);
  function safe(f) { try { return f(); } catch (e) { return null; } }

  // where in a video the palace is now: it loops from the moment it was set (the server's clock)
  function placeIn(w, dur) {
    var elapsed = (w.now + (Date.now() - w.recvAt) - w.since) / 1000;
    if (w.list || w.loop === false) return Math.max(0, elapsed);        // r37.1: played once: where it is (past its end: over)
    return ((elapsed % dur) + dur) % dur;
  }
  // r37.1: what the page learns of the song -- its length, a playlist's tracks, its end -- to the game (each once a song)
  function track(w, ended) {
    if (!w || !M.player) return;
    var dur = safe(function () { return M.player.getDuration(); }) || 0;
    var idx = w.list ? safe(function () { return M.player.getPlaylistIndex(); }) : null;
    var pl = w.list ? safe(function () { return M.player.getPlaylist(); }) : null;
    var count = pl && pl.length ? pl.length : null;
    var d = safe(function () { return M.player.getVideoData(); }) || {};
    var key = (ended ? "end" : "len") + "|" + (w.list ? idx : w.video) + "|" + w.since;
    w.told = w.told || {};
    if (w.told[key] || (!ended && !(dur > 0))) return;
    w.told[key] = true;
    emit("music:track", { video: w.list ? (d.video_id || null) : w.video, list: w.list || null,
                          index: w.list ? (idx == null ? w.index || 0 : idx) : null, dur: dur > 0 ? Math.round(dur * 10) / 10 : null,
                          count: count, ended: !!ended, since: w.since });
  }
  // r36.4: the video loaded at a place (loadVideoById, startSeconds) -- not a seek -- and watched until it plays
  function loadAt(w, from, why) {
    w.loadAt = Date.now();
    w.loadFrom = from;
    w.loading = why;
    w.bufferingAt = 0;
    M.state = null;
    safe(function () { M.player.loadVideoById({ videoId: w.video, startSeconds: from }); });
  }
  function sync(w) {
    var dur = safe(function () { return M.player.getDuration(); }) || 0;
    if (dur >= 2) M.durs[w.video] = dur;
    if (!w.since || !w.now || dur < 2) return;
    var at = placeIn(w, dur);
    M.synced = true;
    track(w, false);
    if (w.loop === false && at >= dur - 0.5) {                       // r37.1: it played its length on the server's clock
      log("this song ended " + clock(at - dur) + " ago on the palace's clock: the server plays the next");
      unquiet(w, null);
      track(w, true);
      return;
    }
    if (Math.abs((safe(function () { return M.player.getCurrentTime(); }) || 0) - at) > 2) {
      log("going to the palace's place in it: " + clock(at) + " of " + clock(dur) + " (loaded there)");
      loadAt(w, at, "sync");
    }
  }
  function canRecover(w) {
    var now = Date.now();
    w.recovered = (w.recovered || []).filter(function (t) { return now - t < RECOVER_WINDOW_MS; });
    return w.recovered.length < RECOVER_MAX;
  }
  // r36.4: a video that will not play is loaded again: from its start when the palace's place in it failed (then not in
  // step with the others), else a few seconds on from where it stopped
  function recover(w, why) {
    w.recovered = w.recovered || [];
    w.recovered.push(Date.now());
    var from, what;
    if (w.loading === "sync") {
      from = 0;
      w.unsynced = true;
      what = "the palace's place in it (" + clock(w.loadFrom) + ") did not play: " + why +
        " -- playing it from its start instead, not in step with the others";
    } else {
      var t = safe(function () { return M.player.getCurrentTime(); });
      if (!(t > 0)) t = w.lastGood || w.loadFrom || 0;
      var dur = M.durs[w.video] || 0;
      from = Math.floor(t) + AHEAD_S;
      if (dur && from >= dur - 1) from = 0;
      what = "it stopped at " + clock(t) + ": " + why + " -- loading it again from " + clock(from);
    }
    log(what + " (try " + w.recovered.length + " of " + RECOVER_MAX + " in 10 min)");
    emit("music:state", { state: "recovering", video: w.video, why: why, from: from });
    M.synced = true;
    M.erred = false;
    loadAt(w, from, "recover");
    watch(w);
  }

  // r36.5: the first video's silence ends: faded in to its volume
  function unquiet(w, why) {
    if (!w || !w.quiet) return;
    w.quiet = false;
    if (why) log(why);
    if (M.cur === w) fadeTo(w.volume, w.fadeMs || 1200);
  }

  // r37.1: the same song already playing here at the place the server says (within 4 s): it plays on -- the next track the
  // player reached by itself, a looping video's start moved by a queued link, the same setting sent again
  function already(w) {
    var c = M.cur;
    if (!c || !M.player || M.erred || (M.state !== "playing" && M.state !== "buffering")) return false;
    if ((c.list || null) !== (w.list || null) || (!w.list && c.video !== w.video)) return false;
    if (w.list && safe(function () { return M.player.getPlaylistIndex(); }) !== (w.index || 0)) return false;
    if (!w.since || !w.now) return false;
    var dur = safe(function () { return M.player.getDuration(); }) || 0;
    var ct = safe(function () { return M.player.getCurrentTime(); });
    if (ct == null || !(dur > 0)) return false;
    var at = placeIn(w, dur);
    if (Math.abs(ct - at) > 4) return false;
    w.quiet = c.quiet; w.quietAt = c.quietAt; w.lastGood = c.lastGood; w.recovered = c.recovered;
    M.cur = w;
    M.synced = true;
    if (!w.quiet) fadeTo(w.volume, 600);
    log("already playing it at the palace's place (" + clock(ct) + "): it plays on" + (w.loop === false ? ", once" : ""));
    return true;
  }

  function setVol(v) {
    M.vol = v;
    if (F.cur && F.el) { F.el.volume = Math.max(0, Math.min(1, v / 100)); return; }      // r37.2: a file plays
    if (M.player && M.ready) safe(function () { M.player.setVolume(Math.round(v)); if (v > 0 && M.player.isMuted()) M.player.unMute(); });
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
    stopFile("a YouTube song");
    M.cur = w;
    M.synced = false;
    M.state = null;
    M.erred = false;
    setVol(0);
    if (w.list) {
      // r37.1: the server's track, at the server's place in it (a track already over there: YouTube moves on, and says so)
      var from = (w.since && w.now) ? Math.floor(placeIn(w, 1e9)) : 0;
      M.player.loadPlaylist({ list: w.list, listType: "playlist", index: w.index || 0, startSeconds: from });
      safe(function () { M.player.setLoop(true); });
      if (from > 0) log("the playlist's track " + ((w.index || 0) + 1) + " at the palace's place in it: " + clock(from));
    } else if (M.durs[w.video] && w.since && w.now) {
      // r36.4: a video whose length this page already knows is loaded at the palace's place at once
      M.synced = true;
      var at = placeIn(w, M.durs[w.video]);
      log("loading it at the palace's place in it: " + clock(at) + " of " + clock(M.durs[w.video]));
      loadAt(w, at, "sync");
    } else {
      // r36.5: its length not known yet: loaded from its start to learn it, then at the palace's place -- silent till then
      w.quiet = !!(w.since && w.now);
      w.quietAt = Date.now();
      M.player.loadVideoById({ videoId: w.video, startSeconds: 0 });
    }
    safe(function () { M.player.unMute(); });
    if (!w.quiet) fadeTo(w.volume, w.fadeMs || 1200);
    watch(w);
  }

  function play(m) {
    var w = { video: m.video, list: m.list, since: m.since, now: m.now, volume: Math.max(0, Math.min(100, Number(m.volume) || 0)),
              fadeMs: m.fadeMs, recvAt: Date.now(), index: m.list ? Math.max(0, Math.floor(Number(m.index) || 0)) : null,
              loop: m.loop !== false, scope: m.scope || null,
              url: typeof m.url === "string" ? m.url : null, name: typeof m.name === "string" ? m.name : null };     // r37.2
    M.want = w;
    if (w.url) {                                                       // r37.2: a file: no YouTube needed
      if (fileAlready(w)) return;
      var playingNow = (F.cur || (M.cur && (M.cur.video || M.cur.list))) && M.vol > 0;
      if (playingNow) fadeTo(0, (w.fadeMs || 1200) / 2, function () { if (M.want === w) startFile(w); });
      else startFile(w);
      return;
    }
    loadApi();
    if (!M.ready) return;
    if (already(w)) return;
    if ((F.cur || (M.cur && (M.cur.video || M.cur.list))) && M.vol > 0) {
      fadeTo(0, (w.fadeMs || 1200) / 2, function () { if (M.want === w) { stopFile("a YouTube song next"); start(w); } });
    } else {
      stopFile("a YouTube song next");
      start(w);
    }
  }

  // ------------------------------------------------------------------ r37.2: a file (an mp3, an mp4...)
  var F = { el: null, cur: null, state: null, stalls: [] };
  var FILE_ERRORS = { 1: "its loading was stopped", 2: "the network failed while loading it", 3: "it could not be decoded",
                      4: "this browser cannot play it" };
  function hostOf(url) { var m = /^https?:\/\/([^\/?#:]+)/i.exec(String(url || "")); return m ? m[1].replace(/^www\./i, "") : ""; }
  function fileNameOf(w) {
    if (w.name) return w.name;
    var p = String(w.url || "").replace(/^https?:\/\/[^\/]+/i, "").split(/[?#]/)[0];
    var n = p.split("/").pop() || p;
    try { n = decodeURIComponent(n); } catch (e) { /* as it is */ }
    return n.length > 60 ? n.slice(0, 57) + "..." : n;
  }
  function fileEl() {
    if (F.el) return F.el;
    var el = document.createElement("audio");          // its sound is all that is wanted: the page is never seen
    el.id = "file";
    el.preload = "auto";
    el.addEventListener("loadedmetadata", function () { if (F.cur) fileMeta(F.cur); });
    el.addEventListener("playing", function () { if (F.cur) filePlaying(F.cur); });
    el.addEventListener("waiting", function () { if (F.cur) fileState(F.cur, "buffering"); });
    el.addEventListener("ended", function () { if (F.cur) fileEnded(F.cur); });
    el.addEventListener("error", function () { if (F.cur) fileError(F.cur); });
    document.body.appendChild(el);
    F.el = el;
    return el;
  }
  // where in the file the page is (a stream starts at the second it was asked from)
  function filePos(w) {
    var t = F.el ? Number(F.el.currentTime) || 0 : 0;
    return (w.mode === "stream" ? (w.streamFrom || 0) : 0) + t;
  }
  function fileState(w, st) {
    if (F.state === st) return;
    F.state = st;
    emit("music:state", { state: st, url: w.url, name: fileNameOf(w), at: Math.round(filePos(w)) });
    setTimeout(function () { if (M.now) M.now("state"); }, 0);
  }
  function fileTrack(w, ended) {
    var key = (ended ? "end" : "len") + "|" + w.since;
    w.told = w.told || {};
    if (w.told[key] || (!ended && !(w.dur > 0))) return;
    w.told[key] = true;
    emit("music:track", { video: null, list: null, url: w.url, index: null, dur: w.dur > 0 ? Math.round(w.dur * 10) / 10 : null,
                          count: null, ended: !!ended, since: w.since });
  }
  function fileNow(why) {
    var w = F.cur;
    if (!w) return;
    var m = { state: F.state || "", title: fileNameOf(w), author: hostOf(w.url), video: "", list: null, url: w.url,
              at: Math.round(filePos(w) * 10) / 10, dur: w.dur > 0 ? Math.round(w.dur * 10) / 10 : 0, track: null, count: null,
              index: null, quiet: !!w.quiet, why: why || "" };
    var key = m.state + "|" + m.url + "|" + m.dur;
    if (why === "tick" && M.nowSent === key && m.state !== "playing") return;
    M.nowSent = key;
    emit("music:now", m);
  }
  function fileStatus() {
    var w = F.cur;
    if (!w || F.state !== "playing") return null;
    var el = F.el, ahead = null;
    try {
      for (var i = 0; i < el.buffered.length; i++) {
        if (el.buffered.start(i) <= el.currentTime && el.currentTime <= el.buffered.end(i)) ahead = el.buffered.end(i) - el.currentTime;
      }
    } catch (e) { /* none */ }
    while (F.stalls.length && Date.now() - F.stalls[0] > 60000) F.stalls.shift();
    var line = "playing the file " + fileNameOf(w) + (w.mode === "stream" ? " (the game's decoder)" : "") + " at " + clock(filePos(w)) +
      (w.dur > 0 ? " of " + clock(w.dur) : "") + ", " + (ahead == null ? "?" : Math.round(ahead)) + " s buffered ahead, its volume " +
      Math.round((el.volume || 0) * 100) + "; " + F.stalls.length + " stall(s) in the last minute";
    log(line);
    return line;
  }
  function stopFile(why) {
    if (!F.cur) return;
    var w = F.cur;
    F.cur = null;
    F.state = null;
    clearInterval(F.watch);
    F.watch = null;
    if (F.el) {
      try { F.el.pause(); } catch (e) { /* stopped */ }
      F.el.removeAttribute("src");
      try { F.el.load(); } catch (e) { /* emptied */ }
    }
    log("the file " + fileNameOf(w) + " stopped (" + why + ")");
  }
  function startFile(w) {
    if (M.cur && M.player && M.ready) { safe(function () { M.player.stopVideo(); }); }
    M.cur = null;
    stopFile("another song");
    F.cur = w;
    F.state = null;
    w.mode = "direct";
    w.quiet = !!(w.since && w.now);                                  // silent until it plays at the palace's place
    w.quietAt = Date.now();
    w.loadAt = Date.now();
    var el = fileEl();
    el.loop = false;
    el.volume = 0;
    M.vol = 0;
    el.src = w.url;
    try { el.load(); } catch (e) { /* the error event says */ }
    log("loading the file " + fileNameOf(w) + " (" + hostOf(w.url) + ")" + (w.loop === false ? ", played once" : ", looping"));
    fileWatch(w);
    if (!w.quiet) { fileGo(w); fadeTo(w.volume, w.fadeMs || 1200); }
  }
  function fileGo(w) {
    if (F.cur !== w || !F.el) return;
    var pr = null;
    try { pr = F.el.play(); } catch (e) { log("the file would not start: " + (e && e.message ? e.message : e)); }
    if (pr && pr.catch) pr.catch(function (e) { if (F.cur === w) log("the file would not start: " + (e && e.message ? e.message : e)); });
  }
  // its length known (direct): to the palace's place in it, then played
  function fileMeta(w) {
    if (w.mode !== "direct") return;
    var dur = Number(F.el.duration);
    if (isFinite(dur) && dur > 0) {
      w.dur = dur;
      fileTrack(w, false);
      if (w.resumeAt != null) {                                      // loaded again after a stall: where it stopped
        try { F.el.currentTime = Math.min(w.resumeAt, Math.max(0, dur - 1)); } catch (e) { /* from its start */ }
        w.resumeAt = null;
      } else if (w.since && w.now) {
        var at = placeIn(w, dur);
        if (w.loop === false && at >= dur - 0.5) {
          log("this song ended " + clock(at - dur) + " ago on the palace's clock: the server plays the next");
          fileTrack(w, true);
          w.quiet = false;
          return;
        }
        if (at > 1) { try { F.el.currentTime = at; } catch (e) { /* from its start */ } }
        log("the file is " + clock(dur) + " long: from the palace's place in it, " + clock(at));
      }
      F.el.loop = w.loop !== false;
    }
    fileGo(w);
  }
  function filePlaying(w) {
    fileState(w, "playing");
    if (w.stallFrom) {
      F.stalls.push(Date.now());
      log("a stall: " + ((Date.now() - w.stallFrom) / 1000).toFixed(1) + " s at " + clock(filePos(w)));
      w.stallFrom = 0;
    }
    if (w.loadAt) {
      log((w.mode === "stream" ? "playing through the game's decoder: " : "playing: ") + "at " + clock(filePos(w)) + ", " +
        ((Date.now() - w.loadAt) / 1000).toFixed(1) + " s after the load");
      w.loadAt = 0;
    }
    w.lastGood = filePos(w);
    if (w.quiet) { w.quiet = false; fadeTo(w.volume, w.fadeMs || 1200); }
  }
  function fileEnded(w) {
    if (w.loop !== false) {                                          // the place's lone song: again, from its start
      if (w.mode === "stream") { log("the file ended: again from its start"); fileStream(w, 0, "loop"); }
      else { try { F.el.currentTime = 0; } catch (e) { /* */ } fileGo(w); }
      return;
    }
    fileState(w, "ended");
    fileTrack(w, true);
  }
  function fileFail(w, code, why) {
    fileState(w, "error");
    clearInterval(F.watch);
    emit("music:state", { state: "error", url: w.url, name: fileNameOf(w), code: code, why: why });
  }
  function fileError(w) {
    var err = F.el && F.el.error, code = err ? err.code : 0;
    if (w.mode === "direct" && (code === 3 || code === 4)) {
      log("the file " + fileNameOf(w) + ": " + (FILE_ERRORS[code] || "error " + code) + " here -- asking the game's decoder");
      fileProbe(w);
      return;
    }
    if (canRecover(w)) { fileRecover(w, FILE_ERRORS[code] || ("error " + code)); return; }
    fileFail(w, "media_" + code, FILE_ERRORS[code] || ("error " + code));
  }
  // the game's decoder: what the file is and how long, then the file as WebM from the palace's place
  function fileProbe(w) {
    w.mode = "probe";
    fetch("/op77/media/probe?u=" + encodeURIComponent(w.url), { cache: "no-store" })
      .then(function (r) { return r.text(); })
      .then(function (text) {
        if (F.cur !== w) return;
        var a = null;
        try { a = JSON.parse(text); } catch (e) {
          var fixed = String(text || "").replace(/"detail":""((?:[^"\\]|\\.)*)""(\s*\}\s*)$/, '"detail":"$1"$2');
          try { a = JSON.parse(fixed); } catch (e2) { a = null; }
        }
        if (!a || typeof a !== "object") { fileFail(w, "probe_unreadable", "the game's decoder gave no answer it could read"); return; }
        if (a.verdict === "transcoded" || a.verdict === "playable") {
          w.dur = Number(a.duration) > 0 ? Number(a.duration) : 0;
          if (w.dur > 0) fileTrack(w, false);
          var at = (w.since && w.now && w.dur > 0) ? placeIn(w, w.dur) : 0;
          if (w.loop === false && w.dur > 0 && at >= w.dur - 0.5) { fileState(w, "ended"); fileTrack(w, true); return; }
          log("the game's decoder plays it (" + (a.audio || "?") + (a.video ? " with " + a.video : "") + " in " + (a.container || "?") +
            (w.dur > 0 ? ", " + clock(w.dur) + " long" : "") + "): from " + clock(at));
          fileStream(w, at, "sync");
          return;
        }
        if (a.verdict === "disabled") { fileFail(w, "no_decoder", "this game cannot decode it (its decoder is not set up here" + (a.detail ? ": " + String(a.detail).slice(0, 80) : "") + ")"); return; }
        fileFail(w, "not_media", "it is not a sound or film file this game can play" + (a.detail ? " (" + String(a.detail).slice(0, 80) + ")" : ""));
      })
      .catch(function (e) { if (F.cur === w) fileFail(w, "probe_failed", "the game's decoder could not be asked (" + (e && e.message ? e.message : e) + ")"); });
  }
  function fileStream(w, from, why) {
    if (F.cur !== w) return;
    w.mode = "stream";
    w.streamFrom = Math.max(0, Math.floor(from || 0));
    w.loadAt = Date.now();
    var el = fileEl();
    el.loop = false;
    el.src = "/op77/media/stream?u=" + encodeURIComponent(w.url) + "&ss=" + w.streamFrom;
    try { el.load(); } catch (e) { /* the error event says */ }
    fileGo(w);
  }
  // a file that stalls: loaded again where it stopped (direct: a seek; through the decoder: the stream from there)
  function fileRecover(w, why) {
    w.recovered = w.recovered || [];
    w.recovered.push(Date.now());
    var at = Math.max(0, w.lastGood || filePos(w));
    log("the file stopped at " + clock(at) + ": " + why + " -- loading it again there (try " + w.recovered.length + " of " + RECOVER_MAX + " in 10 min)");
    emit("music:state", { state: "recovering", url: w.url, name: fileNameOf(w), why: why, from: at });
    if (w.mode === "stream") { fileStream(w, at, "recover"); return; }
    var el = fileEl();
    w.resumeAt = at;                                                // its place: where it stopped (fileMeta)
    w.loadAt = Date.now();
    el.src = w.url;
    try { el.load(); } catch (e) { /* the error event says */ }
    fileGo(w);
  }
  // every 2.5 s: a load not playing after 30 s, or a buffering that does not move on for 30 s, is loaded again
  function fileWatch(w) {
    clearInterval(F.watch);
    F.watch = setInterval(function () {
      if (F.cur !== w) { clearInterval(F.watch); return; }
      var now = Date.now(), pos = filePos(w);
      if (w.quiet && now - (w.quietAt || now) > M.quietMaxMs && w.mode !== "probe") {
        w.quiet = false;
        log("not at the palace's place " + Math.round(M.quietMaxMs / 1000) + " s after it was asked for: heard from where it is");
        fadeTo(w.volume, w.fadeMs || 1200);
        fileGo(w);
      }
      if (w.progAt == null || Math.abs(pos - w.progAt) > 0.25) { w.progAt = pos; w.progT = now; }
      if (F.state === "buffering" && !w.stallFrom) w.stallFrom = now;
      var stuck = (w.loadAt && w.mode !== "probe" && now - w.loadAt > M.stallMs) ||
                  (!w.loadAt && F.state === "buffering" && w.progT && now - w.progT > M.stallMs);
      if (stuck) {
        if (canRecover(w)) fileRecover(w, w.loadAt ? "not playing 30 s after the load" : "buffering for 30 s, not moving on");
        else fileFail(w, "stalled", "it would not play (tried again " + RECOVER_MAX + " times)");
      }
    }, 2500);
  }
  // the same file already playing here at the place the server says (within 4 s): it plays on
  function fileAlready(w) {
    var c = F.cur;
    if (!c || c.url !== w.url || F.state !== "playing" || !(c.dur > 0) || !w.since || !w.now) return false;
    var at = placeIn(w, c.dur);
    if (Math.abs(filePos(c) - at) > 4) return false;
    w.mode = c.mode; w.dur = c.dur; w.streamFrom = c.streamFrom; w.told = c.told; w.lastGood = c.lastGood; w.recovered = c.recovered;
    F.cur = w;
    if (F.el) F.el.loop = w.mode === "direct" && w.loop !== false;
    fadeTo(w.volume, 600);
    log("already playing the file at the palace's place (" + clock(filePos(w)) + "): it plays on" + (w.loop === false ? ", once" : ""));
    fileWatch(w);
    return true;
  }

  var handlers = {
    "music:play": play,
    "music:volume": function (m) {
      var v = Number(m.volume) || 0;
      if (M.want) M.want.volume = v;
      if (F.cur) { F.cur.volume = v; if (!F.cur.quiet) fadeTo(v, 600); return; }  // r37.2: a file
      if (M.cur) { M.cur.volume = v; if (!M.cur.quiet) fadeTo(v, 600); }        // r36.5: a silent first video keeps it for later
    },
    "music:stop": function (m) {
      M.want = null;
      fadeTo(0, (m && m.fadeMs) || 1200, function () {
        if (M.want) return;
        stopFile("silence here");                                       // r37.2
        if (M.player && M.ready) { safe(function () { M.player.stopVideo(); }); M.cur = null; }
      });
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
    var q = v.queue && v.queue.length ? " +" + v.queue.length : "";
    if (!v.on) return '<span class="s off">silent' + q + "</span>";
    return '<span class="s on">' + (v.list ? "playlist" : (v.url ? "file" : "video")) + " " + esc(v.volume) + "%" + q + "</span>";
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
    else txt = "Playing <b>" + (v.list ? "the playlist " + esc(v.list) : (v.url ? "the file " + esc(v.title || v.url) : "the video " + esc(v.video))) + "</b>" +
      (v.list ? " (track " + ((v.index || 0) + 1) + (v.count ? " of " + esc(v.count) : "") + ")" : "") + " at <b>" + esc(v.volume) +
      "%</b> (set by " + esc(v.by) + ").";
    $("now").innerHTML = txt;
    $("vol").value = v ? v.volume : (P.data.defaultVolume || 35);
    $("vol-v").textContent = $("vol").value + "%";
    renderFx();
    renderDeck(v);
  }
  // r37.1: the deck -- what plays (its title once a game told it, the playlist's track), back, skip, the queue
  function itemName(it) {
    if (!it) return "";
    if (it.title) return it.title;
    return it.list ? "the playlist " + it.list : (it.url ? "the file " + it.url : "the video " + it.video);
  }
  function renderDeck(v) {
    var playing = !!(v && v.on);
    var q = (v && v.queue) || [];
    $("b-prev").disabled = !playing;
    $("b-next").disabled = !playing || (!v.list && !q.length);
    $("b-qclear").disabled = !q.length;
    var d;
    if (!v) d = "Nothing of its own here.";
    else if (!v.on) d = "Silent here" + (q.length ? " -- " + q.length + " queued: Skip or Play now starts them." : ".");
    else {
      // what follows, in the server's order (server/music.lua advance): a playlist's next track; past its last track the
      // queue's next link, else its first track again; a video: the queue, else it loops
      var last = v.list && v.count && (v.index || 0) + 1 >= v.count;
      var then = v.loop ? " (loops: nothing queued)"
        : v.list ? (last ? (q.length ? " -- its last track: then the queue" : " -- its last track: then its first again")
                         : " -- then its next track" + (q.length ? ", the queue after its last" : ""))
        : (q.length ? " -- then the queue" : "");
      d = "Now: <b>" + esc(itemName(v)) + "</b>" + (v.list ? " -- track " + ((v.index || 0) + 1) + (v.count ? " of " + esc(v.count) : "") : "") + then;
    }
    $("dnow").innerHTML = d;
    var html = "";
    q.forEach(function (it, i) {
      html += '<div class="q"><span class="i">' + (i + 1) + '</span><span class="t">' + esc(itemName(it)) + "</span>" +
        (it.by ? '<span class="b">' + esc(it.by) + "</span>" : "") + '<button class="btn" data-n="' + (i + 1) + '">Remove</button></div>';
    });
    $("queue").innerHTML = html || '<div class="empty">The queue is empty: paste a link and Add to queue.</div>';
    $("qinfo").textContent = q.length ? q.length + " queued (at most " + ((P.data && P.data.maxQueue) || 50) + ")" : "";
  }
  // r37: the place's sound: its own preset, or what it inherits (a wider setting's, else the palace's default for it)
  function fxOf(scope) {
    var d = P.data || {}, fx = d.fx || {};
    if (scope === "all") return fx.all || null;
    var k = scope.split(":"), kind = k[0], id = k.slice(1).join(":");
    if (kind === "floor") return (fx.floors || {})[id] || null;
    if (kind === "sector") return (fx.sectors || {})[id] || null;
    return null;
  }
  function renderFx() {
    var d = P.data || {}, sel = $("fx");
    if (!sel) return;
    var presets = d.fxPresets || [];
    var own = fxOf(P.sel);
    var html = '<option value="">' + esc("Inherit (" + (d.fxDefault && d.fxDefault[P.sel] ? d.fxDefault[P.sel] : "the wider setting's") + ")") + "</option>";
    presets.forEach(function (p) {
      html += '<option value="' + esc(p.id) + '"' + (own === p.id ? " selected" : "") + ">" + esc(p.name) + "</option>";
    });
    sel.innerHTML = html;
    $("fx-note").textContent = d.fxLive ? "" : "Heard in players' games once Open77 applies page sound effects (until then the music plays as it is).";
  }
  function openPanel(m) {
    P.data = m.panel || { floors: [], sectors: [] };
    P.place = m.place || null;
    // r37.6: the Sky Studio is its own place to play music: opened in it (its DJ booth, up or down in its pit), the panel is on it
    if (P.place && P.place.studio && P.place.sector) P.sel = "sector:" + P.place.sector;
    else if (P.place && P.place.sector && !(P.data.sectorSet || {})[P.place.sector] && P.place.floor) P.sel = "floor:" + P.place.floor;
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
    if (!link) { $("status").className = "status bad"; $("status").textContent = "Paste a YouTube link or an mp3/mp4 link first."; return; }
    ask("play", { link: link });
  });
  $("b-queue").addEventListener("click", function () {
    var link = ($("link").value || "").trim();
    if (!link) { $("status").className = "status bad"; $("status").textContent = "Paste a YouTube link or an mp3/mp4 link first."; return; }
    ask("queue", { link: link });
  });
  $("b-next").addEventListener("click", function () { ask("next"); });
  $("b-prev").addEventListener("click", function () { ask("prev"); });
  $("b-qclear").addEventListener("click", function () { ask("clearqueue"); });
  $("queue").addEventListener("click", function (e) {
    var b = e.target.closest("button[data-n]");
    if (b) ask("unqueue", { n: Number(b.getAttribute("data-n")) });
  });
  $("b-stop").addEventListener("click", function () { ask("stop"); });
  $("b-clear").addEventListener("click", function () { ask("clear"); });
  $("vol").addEventListener("input", function () { $("vol-v").textContent = $("vol").value + "%"; });
  $("b-vol").addEventListener("click", function () { ask("volume", { volume: Number($("vol").value) }); });
  $("b-fx").addEventListener("click", function () { ask("fx", { fx: String($("fx").value || "").slice(0, 24) }); });
  $("close").addEventListener("click", function () { closePanel(false); });
  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape" && $("panel").className === "open") { e.preventDefault(); closePanel(false); }
    if (e.key === "Enter" && document.activeElement === $("link")) { e.preventDefault(); (e.shiftKey ? $("b-queue") : $("b-play")).click(); }
  });

  if (O && O.on) {
    Object.keys(handlers).forEach(function (ev) {
      O.on(ev, function (payload) { try { handlers[ev](payload || {}); } catch (e) { log(ev + ": " + (e && e.message ? e.message : e)); } });
    });
  }
  window.PalaceMusic = { M: M, P: P, F: F, handlers: handlers };
  if (O && O.ready) O.ready();
  emit("music:hello", {});
})();
