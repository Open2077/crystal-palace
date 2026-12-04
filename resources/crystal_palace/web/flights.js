/* Crystal Palace: Orbital Air's booking menu (r37.3). client/flights.lua sends "flights:menu" (the classes and their
 * prices, the balance, the wait for the next shuttle), "flights:scan" (the payment went through: the hand scan, ms long),
 * "flights:result" (a refusal or a note) and "flights:hide". Booking asks the server ("flights:book"); Close or Esc sends
 * "flights:close" (not during the scan: the launch follows it). */
(function () {
  "use strict";
  var O = window.Open77;
  var $ = function (id) { return document.getElementById(id); };
  function emit(ev, p) { try { if (O && O.emit) O.emit(ev, p || {}); } catch (e) { /* a browser without the bridge */ } }
  function log(t) { emit("flights:log", { text: String(t).slice(0, 200) }); }
  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  var M = null, scanning = false, toastTimer = null, scanTimer = null;
  function money(n) { return (Math.round(Number(n) || 0)).toLocaleString("en-US"); }

  // r39: pay with Eddies or Bank -- the server sends the accounts with their balances and the player's last choice
  var pay = null;
  function accounts() { return (M && M.accounts && M.accounts.length) ? M.accounts : null; }
  function choosePay() {
    var a = accounts();
    if (!a) { pay = null; return; }
    var ok = false;
    for (var i = 0; i < a.length; i++) if (a[i].id === pay) ok = true;
    if (!ok) pay = M.pay || a[0].id;
  }
  function renderPay() {
    var a = accounts(), box = $("pay");
    if (!a) { box.classList.add("hidden"); return false; }
    var html = '<span class="paylabel">Pay with</span>';
    a.forEach(function (x) {
      html += '<button class="payopt' + (x.id === pay ? " sel" : "") + '" data-pay="' + esc(x.id) + '" role="radio" aria-checked="' +
        (x.id === pay ? "true" : "false") + '"><span class="pn">' + esc(x.label) + '</span><span class="pb">' +
        (x.balance != null ? money(x.balance) : "--") + '</span></button>';
    });
    box.innerHTML = html;
    box.classList.remove("hidden");
    $("payNote").classList.toggle("hidden", M.payments !== "refused");
    return true;
  }

  function toast(ok, text) {
    var t = $("toast");
    t.textContent = text || "";
    t.className = "toast show " + (ok ? "ok" : "err");
    if (toastTimer) clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { t.className = "toast"; }, 5000);
  }

  function show(which) {
    $("choose").classList.toggle("hidden", which !== "choose");
    $("scan").classList.toggle("hidden", which !== "scan");
  }

  function render() {
    if (!M) return;
    $("panel").classList.remove("hidden");
    choosePay();
    var shown = renderPay();
    $("balance").textContent = (!shown && M.balance != null) ? ("Balance: " + money(M.balance) + " " + (M.currency || "")) : "";
    var w = Number(M.wait) || 0;
    $("wait").classList.toggle("hidden", w <= 0);
    $("wait").textContent = w > 0 ? ("The next shuttle boards in " + w + " s.") : "";
    var html = "";
    (M.classes || []).forEach(function (c) {
      html += '<div class="cls ' + esc(c.id) + '"><div class="label">' + esc(c.label) + '</div>' +
        '<div class="perks">' + esc(c.perks) + '</div>' +
        '<div class="price">' + money(c.price) + ' <small>' + esc(M.currency || "") + '</small></div>' +
        '<button data-book="' + esc(c.id) + '"' + (w > 0 || M.booking ? " disabled" : "") + '>Pay &amp; scan hand</button></div>';
    });
    $("classes").innerHTML = html;
    show("choose");
  }

  function hide() {
    M = null; scanning = false;
    if (scanTimer) { clearInterval(scanTimer); scanTimer = null; }
    $("panel").classList.add("hidden");
  }

  document.addEventListener("click", function (ev) {
    var b = ev.target.closest ? ev.target.closest("button") : null;
    if (!b || b.disabled) return;
    var p = b.getAttribute("data-pay");
    if (p && M && !scanning) { pay = p; renderPay(); log("pay with " + p); return; }
    var a = b.getAttribute("data-book");
    if (a) {
      var bs = document.querySelectorAll("button[data-book]");
      for (var i = 0; i < bs.length; i++) bs[i].disabled = true;
      toast(true, "Processing payment...");
      var fm = { class: a }; if (pay) fm.pay = pay; emit("flights:book", fm);
      return;
    }
    if (b.id === "close" && !scanning) { hide(); emit("flights:close", {}); }
  });
  document.addEventListener("keydown", function (ev) {
    if (ev.key === "Escape" && M && !scanning) { ev.preventDefault(); hide(); emit("flights:close", {}); }
  });

  var handlers = {
    "flights:menu": function (m) { M = m; render(); },
    "flights:result": function (r) {
      toast(!!r.ok, r.text || "");
      if (!r.ok && M) render();
    },
    "flights:scan": function (s) {
      M = M || {};
      scanning = true;
      $("panel").classList.remove("hidden");
      show("scan");
      var sc = document.querySelector(".scanner");
      sc.classList.remove("done");
      $("scanText").textContent = "SCANNING HAND...";
      var ms = Number(s.ms) || 3000, t0 = Date.now();
      $("scanBar").style.width = "0%";
      if (scanTimer) clearInterval(scanTimer);
      scanTimer = setInterval(function () {
        var u = Math.min(1, (Date.now() - t0) / ms);
        $("scanBar").style.width = Math.round(u * 100) + "%";
        if (u >= 1) {
          clearInterval(scanTimer); scanTimer = null;
          sc.classList.add("done");
          $("scanText").textContent = "IDENTITY CONFIRMED -- BOARDING " + String(s.class || "").toUpperCase();
        }
      }, 50);
      toast(true, "Payment accepted. Flight #" + (s.n || "") + ".");
    },
    "flights:hide": function () { hide(); }
  };
  if (O && O.on) {
    Object.keys(handlers).forEach(function (ev) {
      O.on(ev, function (payload) { try { handlers[ev](payload || {}); } catch (e) { log(ev + ": " + (e && e.message ? e.message : e)); } });
    });
  }
  window.CP_FLIGHTS = handlers;
  emit("flights:hello", {});
  try { if (O && O.ready) O.ready(); } catch (e) { /* no bridge */ }
})();
