/* open77_vantaos -- web/palace.js -- the Crystal Palace's own program on VANTA//OS (ours, not upstream's).
 *
 * Three tabs: the cameras (a picture of each; the operator's "Watch live" puts the palace's real camera view on the
 * screen), the station (every level, who is where), the checkpoints' latest scans. Which tab and which camera is part
 * of the console's shared document; who is where and the scans come only to staff ("os:palace", from crystal_palace's
 * staff monitor) and are never put into the document.
 */
(function () {
  "use strict";
  const C = window.VantaCore;
  const I = window.VantaIcons;
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);

  const CAMS = [
    ["CAM01", "Dock 1 checkpoint", "Sky Port"], ["CAM02", "Dock 2 checkpoint", "Sky Port"], ["CAM03", "Dock 3 checkpoint", "Sky Port"],
    ["CAM04", "Sky Deck lobby", "Sky Port"], ["CAM05", "Galleria", "Galleria level"], ["CAM06", "Palace Cinema", "Cinema level"],
    ["CAM07", "Sky Garden", "Garden level"], ["CAM08", "West casino", "Casino ring"], ["CAM09", "East casino", "Casino ring"],
    ["CAM10", "Sky Lounge", "Casino ring"], ["CAM11", "Terrarium", "Casino ring"], ["CAM12", "Snow Realm", "Casino ring"],
    ["CAM13", "Arms Market", "Casino ring"], ["CAM14", "Food Hall", "Casino ring"], ["CAM15", "Grand Hotel lobby", "Resort ring"],
    ["CAM16", "Pool deck and Sky Bar", "Resort ring"], ["CAM17", "Maintenance lobby", "Maintenance"], ["CAM18", "Maintenance corridor", "Maintenance"],
    ["CAM19", "Security office", "Maintenance"],
  ];
  // the levels from the top: how high on the drawing, how wide, whose sectors they are
  const LEVELS = [
    ["Head Admin Dome", 0.085, 0.13, /^T2/], ["Sky Port", 0.15, 0.3, /^(T1|T3|SH|STU)/], ["Garden level", 0.3, 0.27, /^(W3|C5)$/],
    ["Resort ring", 0.385, 0.45, /^(U\d|HE|HW|CN|C2|C8|NCS1[4-9]|NCE1[4-9])$/], ["Galleria level", 0.475, 0.28, /^(W2|W2C|V[PHS]|C4)$/],
    ["Casino ring", 0.56, 0.48, /^(L\d+|LB|C1|C7|MB|NCS([1-9]|1[0-2])|NCE([1-9]|1[0-2]))$/], ["Cinema level", 0.68, 0.24, /^(W1|C3|CD|CE|CW|RC|OB|OH|NCS13|NCE13)$/],
    ["Penthouses", 0.75, 0.38, /^(P[HPL]|C9|NC[SEH]2[0-4])/], ["Maintenance", 0.84, 0.15, /^(MT|CQ|SR|SL|SP)/],
  ];

  const ICONS = {
    palace: '<svg viewBox="0 0 32 32" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" stroke-linecap="round" style="color:#34f1ff">' +
      '<path d="M16 3v26"/><ellipse cx="16" cy="10" rx="8" ry="2.6"/><ellipse cx="16" cy="16.5" rx="12.5" ry="3.6" stroke="#ff2b45"/><ellipse cx="16" cy="23" rx="7" ry="2.3"/></svg>',
  };

  /** the station from the side, the level `on` lit; each level can be clicked */
  function drawing(w, h, on, people) {
    const x = w / 2;
    let s = "";
    const t = w * 0.028;
    for (let y = 0.04; y < 0.95; y += 0.032) {
      s += '<path d="M' + (x - t) + " " + h * y + "L" + (x + t) + " " + h * (y + 0.032) + "M" + (x + t) + " " + h * y + "L" + (x - t) + " " + h * (y + 0.032) + '" stroke="#ff2b45" stroke-opacity=".34"/>';
    }
    s += '<path d="M' + (x - t) + " " + h * 0.04 + "V" + h * 0.95 + "M" + (x + t) + " " + h * 0.04 + "V" + h * 0.95 + "M" + x + " 4V" + (h - 4) + '" stroke="#ff2b45" stroke-width="1.8"/>';
    LEVELS.forEach((l, i) => {
      const lit = i === on;
      const k = lit ? "#34f1ff" : "#ff2b45";
      const o = lit ? 1 : 0.55;
      const cy = h * l[1];
      const rx = w * l[2];
      const ry = rx * 0.15;
      for (let a = 15; a < 360; a += 30) {
        const c = Math.cos((a * Math.PI) / 180);
        const q = Math.sin((a * Math.PI) / 180);
        s += '<path d="M' + (x + c * t) + " " + (cy + q * 4) + "L" + (x + c * rx) + " " + (cy + q * ry) + '" stroke="' + k + '" stroke-opacity="' + o * 0.3 + '"/>';
      }
      s += '<g data-level="' + i + '"><ellipse cx="' + x + '" cy="' + cy + '" rx="' + rx + '" ry="' + ry + '" fill="' + (lit ? "rgba(52,241,255,.10)" : "rgba(0,0,0,.01)") + '" stroke="' + k + '" stroke-opacity="' + o + '" stroke-width="' + (lit ? 3 : 1.8) + '"/>' +
        '<ellipse cx="' + x + '" cy="' + (cy + 5) + '" rx="' + rx * 0.96 + '" ry="' + ry * 0.94 + '" stroke="' + k + '" stroke-opacity="' + o * 0.5 + '"/>';
      const n = people ? people[i] : 0;
      if (n) s += '<circle cx="' + (x + rx) + '" cy="' + cy + '" r="11" fill="#ffc04a"/><text x="' + (x + rx) + '" y="' + (cy + 4.5) + '" text-anchor="middle" font-size="13" font-weight="700" fill="#1a0408">' + n + "</text>";
      s += "</g>";
    });
    return '<svg width="' + w + '" height="' + h + '" viewBox="0 0 ' + w + " " + h + '" fill="none">' + s + "</svg>";
  }

  let feed = null;          // the staff monitor's list, or null: nobody told this player anything
  let asked = "";

  const palace = {
    mount(body, ctx) {
      body.innerHTML =
        '<div class="pal"><div class="tabs">' + [["cams", "CAMERAS"], ["station", "STATION"], ["scans", "CHECKPOINTS"]].map((t) => '<button data-tab="' + t[0] + '">' + t[1] + "</button>").join("") +
        '<span class="grow"></span><span class="live"></span></div>' +
        '<div class="pane cams"><div class="big"><div class="pic"></div><div class="info"><div class="id"></div><div class="nm"></div><div class="ar"></div><div class="st"></div><button class="watch" data-watch="1">WATCH LIVE</button><div class="ht">The camera fills your screen. E brings you back.</div></div></div>' +
        '<div class="thumbs scroll">' + CAMS.map((c) => '<div class="th" data-cam="' + c[0] + '" style="background-image:url(palace/' + c[0].toLowerCase() + '.jpg)"><span>' + c[0].slice(3) + "</span></div>").join("") + "</div></div>" +
        '<div class="pane station"><div class="draw"></div><div class="lvls scroll"></div></div><div class="pane scans scroll"></div></div>';
      const $ = (q) => body.querySelector(q);
      const act = (k, v) => ctx.act([["s", "app.palace." + k, v]]);
      body.addEventListener("click", (e) => {
        if (!ctx.isOp()) return;
        const t = e.target.closest("[data-tab]");
        if (t) return act("tab", t.dataset.tab);
        const c = e.target.closest("[data-cam]");
        if (c) return act("cam", c.dataset.cam);
        const l = e.target.closest("[data-level]");
        if (l) return act("lvl", Number(l.dataset.level));
        if (e.target.closest("[data-watch]")) {
          asked = C.obj(ctx.doc.app && ctx.doc.app.palace).cam || "CAM01";
          ctx.emit("os:camera", { id: asked });
        }
      });
      body.addEventListener("dblclick", (e) => {
        const c = e.target.closest("[data-cam]");
        if (c && ctx.isOp()) ctx.emit("os:camera", { id: c.dataset.cam });
      });
      let key = "";
      return {
        update(doc) {
          const st = C.obj(doc.app && doc.app.palace);
          const tab = st.tab === "station" || st.tab === "scans" ? st.tab : "cams";
          const cam = CAMS.find((c) => c[0] === st.cam) || CAMS[0];
          const lvl = typeof st.lvl === "number" && LEVELS[st.lvl] ? st.lvl : 5;
          const k = tab + cam[0] + lvl + "|" + ctx.isOp() + "|" + (feed ? feed.at + feed.aboard : "-");
          if (k === key) return;
          key = k;
          body.querySelectorAll("[data-tab]").forEach((b) => b.classList.toggle("on", b.dataset.tab === tab));
          body.querySelectorAll(".pane").forEach((p) => p.classList.toggle("hidden", !p.classList.contains(tab)));
          $(".live").innerHTML = feed ? '<i></i><b>' + esc(feed.aboard) + "</b> ABOARD" + (feed.alerts ? ' <b class="red">' + esc(feed.alerts) + " ALERT" + (feed.alerts > 1 ? "S" : "") + "</b>" : "") : "";
          if (tab === "cams") {
            $(".pic").style.backgroundImage = "url(palace/" + cam[0].toLowerCase() + ".jpg)";
            $(".info .id").textContent = cam[0];
            $(".info .nm").textContent = cam[1];
            $(".info .ar").textContent = cam[2];
            $(".info .st").innerHTML = "<i></i>ONLINE";
            $(".watch").disabled = !ctx.isOp();
            body.querySelectorAll("[data-cam]").forEach((d) => d.classList.toggle("on", d.dataset.cam === cam[0]));
            return;
          }
          const rows = feed ? C.arr(feed.rows) : [];
          if (tab === "station") {
            const n = LEVELS.map((l) => rows.reduce((a, r) => a + (l[3].test(r.id) ? r.count | 0 : 0), 0));
            $(".draw").innerHTML = drawing(372, 540, lvl, n);
            const mine = rows.filter((r) => LEVELS[lvl][3].test(r.id));
            $(".lvls").innerHTML =
              "<h4>" + esc(LEVELS[lvl][0]) + "</h4>" +
              (!feed ? '<p class="mu">Who is where: for the palace\'s staff.</p>'
                : mine.length ? mine.map((r) => '<div class="sec' + (r.alert ? " red" : "") + '"><div><b>' + esc(r.name) + "</b><span>" + esc(r.count) + "</span></div><p>" + esc(r.who || "") + "</p></div>").join("")
                : '<p class="mu">Nobody is here.</p>') +
              "<h4>ALL LEVELS</h4>" + LEVELS.map((l, i) => '<div class="lv' + (i === lvl ? " on" : "") + '" data-level="' + i + '"><span>' + esc(l[0]) + "</span><b>" + (feed ? n[i] || "" : "") + "</b></div>").join("");
            return;
          }
          const scans = feed ? C.arr(feed.scans) : [];
          $(".pane.scans").innerHTML = !feed ? '<p class="mu">The checkpoints\' scans: for the palace\'s staff.</p>'
            : scans.length ? '<table><tr><th>TIME</th><th>NAME</th><th>CHECKPOINT</th><th>RESULT</th></tr>' +
              scans.map((s) => "<tr><td>" + esc(s.at) + "</td><td>" + esc(s.name) + "</td><td>" + esc(s.where) + '</td><td class="' + (/clear|ok|pass/i.test(s.result) ? "gr" : "red") + '">' + esc(s.result) + "</td></tr>").join("") + "</table>"
            : '<p class="mu">No scan yet today.</p>';
        },
      };
    },
    /** "os:palace": the staff monitor's list, every few seconds */
    feed(p) {
      feed = p && typeof p === "object" && p.at ? p : null;
    },
  };

  C.APPS.palace = { title: "Palace", w: 940, h: 640, minW: 820, minH: 520 };
  C.DOCK.unshift("palace");
  I.palace = ICONS.palace;
  window.VantaApps.palace = palace;
})();
