/* Crystal Palace: a Food Hall venue's menu (r37.3). client/food.lua sends "food:menu" (the venue, its dishes with their
 * prices and stock, open or closed, the player's balance, whether they are staff) and "food:result" (what the server did);
 * every button only ASKS the server ("food:buy", "food:staff"); Close or Esc sends "food:close". */
(function () {
  "use strict";
  var O = window.Open77;
  var $ = function (id) { return document.getElementById(id); };
  function emit(ev, p) { try { if (O && O.emit) O.emit(ev, p || {}); } catch (e) { /* a browser without the bridge */ } }
  function log(t) { emit("food:log", { text: String(t).slice(0, 200) }); }
  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  var M = null, tab = "order", toastTimer = null;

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
    toastTimer = setTimeout(function () { t.className = "toast"; }, 4200);
  }

  function setTab(name) {
    tab = (name === "staff" && M && M.staff) ? "staff" : "order";
    var tabs = document.querySelectorAll(".tab");
    for (var i = 0; i < tabs.length; i++) tabs[i].classList.toggle("active", tabs[i].getAttribute("data-tab") === tab);
    $("order").classList.toggle("hidden", tab !== "order");
    $("staff").classList.toggle("hidden", tab !== "staff");
  }

  function render() {
    if (!M) return;
    $("name").textContent = M.name || "";
    var badge = $("openBadge");
    badge.textContent = M.open ? "OPEN" : "CLOSED";
    badge.className = "badge " + (M.open ? "open" : "closed");
    choosePay();
    var shown = renderPay();
    $("balance").textContent = (!shown && M.balance != null) ? ("Balance: " + money(M.balance) + " " + (M.currency || "")) : "";
    $("closedNote").classList.toggle("hidden", !!M.open);
    $("staffTab").classList.toggle("hidden", !M.staff);
    if (!M.staff && tab === "staff") setTab("order");
    var html = "";
    (M.items || []).forEach(function (d) {
      var out = d.stock <= 0, low = !out && d.stock <= 3;
      html += '<div class="item">' +
        '<div class="label">' + esc(d.label) + '</div>' +
        '<div class="desc">' + esc(d.desc) + '</div>' +
        '<div class="row"><span class="price">' + money(d.price) + ' ' + esc(M.currency || "") + '</span>' +
        '<span class="left' + (out ? " out" : (low ? " low" : "")) + '">' + (out ? "Sold out" : (d.stock + " left")) + '</span></div>' +
        '<button class="buy" data-buy="' + esc(d.id) + '"' + ((out || !M.open) ? " disabled" : "") + '>Buy</button>' +
        '</div>';
    });
    $("items").innerHTML = html || '<div class="desc">Nothing on the menu.</div>';
    var rows = "";
    (M.items || []).forEach(function (d) {
      rows += '<tr><td>' + esc(d.label) + '</td><td>' + d.stock + '</td>' +
        '<td><button data-add="' + esc(d.id) + '" data-n="1">+1</button><button data-add="' + esc(d.id) + '" data-n="5">+5</button>' +
        '<button data-add="' + esc(d.id) + '" data-n="10">+10</button><button data-add="' + esc(d.id) + '" data-n="25">+25</button></td>' +
        '<td><input type="number" min="0" max="' + (M.maxStock || 999) + '" value="' + d.stock + '" id="set_' + esc(d.id) + '">' +
        '<button data-set="' + esc(d.id) + '">Set</button></td>' +
        '<td><input type="number" min="0" value="' + d.price + '" id="price_' + esc(d.id) + '">' +
        '<button data-price="' + esc(d.id) + '">Save</button></td></tr>';
    });
    $("stockRows").innerHTML = rows;
    $("openToggle").textContent = M.open ? "Close the venue" : "Open the venue";
    if (M.note) toast(true, M.note);
  }

  document.addEventListener("click", function (ev) {
    var b = ev.target.closest ? ev.target.closest("button") : null;
    if (!b || b.disabled || !M) return;
    var a;
    if ((a = b.getAttribute("data-pay"))) { pay = a; renderPay(); log("pay with " + a); return; }
    if ((a = b.getAttribute("data-buy"))) { var bm = { item: a }; if (pay) bm.pay = pay; emit("food:buy", bm); b.disabled = true; return; }
    if ((a = b.getAttribute("data-add"))) { emit("food:staff", { op: "add", item: a, n: Number(b.getAttribute("data-n")) || 1 }); return; }
    if ((a = b.getAttribute("data-set"))) { emit("food:staff", { op: "set", item: a, n: Number(($("set_" + a) || {}).value) }); return; }
    if ((a = b.getAttribute("data-price"))) { emit("food:staff", { op: "price", item: a, price: Number(($("price_" + a) || {}).value) }); return; }
    if ((a = b.getAttribute("data-all"))) { emit("food:staff", { op: "stockall", n: Number(a) || 10 }); return; }
    if ((a = b.getAttribute("data-tab"))) { setTab(a); return; }
    if (b.id === "openToggle") { emit("food:staff", { op: M.open ? "close" : "open" }); return; }
    if (b.id === "close") { hide(); emit("food:close", {}); }
  });

  document.addEventListener("keydown", function (ev) {
    if (ev.key === "Escape" && M) { ev.preventDefault(); hide(); emit("food:close", {}); }
  });

  function hide() { M = null; $("menu").classList.add("hidden"); }

  var handlers = {
    "food:menu": function (m) {
      var first = !M || M.venue !== m.venue;
      M = m;
      $("menu").classList.remove("hidden");
      if (first) setTab("order");
      render();
    },
    "food:result": function (r) { toast(!!r.ok, r.text || ""); },
    "food:hide": function () { hide(); }
  };
  if (O && O.on) {
    Object.keys(handlers).forEach(function (ev) {
      O.on(ev, function (payload) { try { handlers[ev](payload || {}); } catch (e) { log(ev + ": " + (e && e.message ? e.message : e)); } });
    });
  }
  window.CP_FOOD = handlers;          // the tests drive the page through this
  emit("food:hello", {});
  try { if (O && O.ready) O.ready(); } catch (e) { /* no bridge */ }
})();
