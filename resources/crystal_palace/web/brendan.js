/* Brendan's menu: every button only ASKS the game (Open77.emit("act", ...)), which asks the server; his lines come back
 * as "line". Keys: 1 joke, 2 drink, 3 chat, 4 bye (when the text box is not being typed in), Enter says the text, Esc closes. */
(function () {
  "use strict";
  var O = window.Open77;
  var $ = function (id) { return document.getElementById(id); };
  var S = { open: false, drinks: [], talkTimer: 0 };
  function emit(ev, payload) { try { if (O && O.emit) O.emit(ev, payload || {}); } catch (e) { /* no bridge in a browser */ } }
  function setLine(text) {
    $("line").textContent = text || "...";
    var menu = $("menu");
    menu.classList.add("talking");
    clearTimeout(S.talkTimer);
    S.talkTimer = setTimeout(function () { menu.classList.remove("talking"); }, Math.min(4000, 600 + 35 * (text || "").length));
  }
  function showDrinks(on) { $("drinks").classList.toggle("hidden", !on); }
  function renderDrinks() {
    var box = $("drinks");
    box.innerHTML = "";
    S.drinks.forEach(function (d) {
      var b = document.createElement("button");
      b.textContent = d.name;
      b.addEventListener("click", function () { emit("act", { act: "drink", drink: d.id }); showDrinks(false); });
      box.appendChild(b);
    });
  }
  function act(name) {
    if (name === "drink") { showDrinks(true); emit("act", { act: "drink" }); return; }
    showDrinks(false);
    emit("act", { act: name });
  }
  function close() { if (!S.open) return; emit("close", {}); }
  Array.prototype.forEach.call(document.querySelectorAll("#main button"), function (b) {
    b.addEventListener("click", function () { act(b.getAttribute("data-act")); });
  });
  $("close").addEventListener("click", close);
  $("say").addEventListener("submit", function (e) {
    e.preventDefault();
    var t = $("text").value.replace(/^\s+|\s+$/g, "");
    if (!t) return;
    emit("act", { act: "say", text: t.slice(0, 200) });
    $("text").value = "";
  });
  document.addEventListener("keydown", function (e) {
    if (!S.open) return;
    var k = (e.key || "").toLowerCase();
    if (k === "escape") { e.preventDefault(); close(); return; }
    if (e.target && e.target.tagName === "INPUT") return;
    if (k === "1") act("joke"); else if (k === "2") act("drink"); else if (k === "3") act("chat"); else if (k === "4") act("bye");
  });
  var handlers = {
    open: function (m) {
      S.open = true;
      S.drinks = m.drinks || [];
      renderDrinks();
      showDrinks(false);
      $("place").textContent = "Refreshment unit" + (m.place ? " · " + m.place : "");
      setLine("...");
      $("menu").classList.remove("hidden");
    },
    line: function (r) {
      setLine(r.text);
      if (r.act === "drinkMenu") showDrinks(true);
      else if (r.act === "drink") showDrinks(false);
    },
    close: function () {
      S.open = false;
      $("menu").classList.add("hidden");
      $("text").value = "";
      showDrinks(false);
    }
  };
  if (O && O.on) {
    Object.keys(handlers).forEach(function (ev) {
      O.on(ev, function (payload) {
        try { handlers[ev](payload || {}); } catch (e) { emit("log", { text: "handler " + ev + ": " + e.message }); }
      });
    });
  }
  window.BrendanUI = { handlers: handlers, S: S };
  if (O && O.ready) O.ready();
})();
