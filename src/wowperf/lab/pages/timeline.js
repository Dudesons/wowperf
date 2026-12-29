(function () {
  var byId = function (id) { return document.getElementById(id); };
  var all = function (what, from) {
    return [].slice.call((from || document).querySelectorAll(what));
  };
  var timeline = byId("la-frise");
  var plot = byId("fr-plot");
  var pane = byId("fr-vue");
  var who = byId("fr-qui");
  var source = byId("fr-source");
  var kills = byId("fr-kills");
  var casts = byId("fr-sorts");
  var chips = all("[data-pick]");
  var zooms = all("[data-from]");
  var whole = +plot.getAttribute("data-seconds");
  var least = +plot.getAttribute("data-least");
  var from = 0;
  var to = whole;
  var drag = null;

  // Show one pane, one scope and one source of what is drawn, and mark what is the player's.
  function apply() {
    // The legend takes the colours of the chart shown: a player may tank one pull and not the next.
    var family = "raid";
    all(".fr-pane", plot).forEach(function (each) {
      each.hidden = each.getAttribute("data-pane") !== pane.value;
      if (each.hidden) { return; }
      all("[data-scope]", each).forEach(function (one) {
        one.hidden = one.getAttribute("data-scope") !== who.value;
        if (!one.hidden && one.hasAttribute("data-tank")) { family = "tank"; }
      });
      all("[data-alone]", each).forEach(function (one) {
        // An SVG element has no hidden property: the attribute alone holds it.
        if (one.getAttribute("data-alone") === source.value) {
          one.removeAttribute("hidden");
        } else {
          one.setAttribute("hidden", "");
        }
      });
    });
    var chosen = who.options[who.selectedIndex];
    plot.classList.toggle("fr-one", !!source.value);
    plot.classList.toggle("fr-player", !chosen.hasAttribute("data-group"));
    all("[data-player]", plot).forEach(function (each) {
      each.classList.toggle("fr-his", each.getAttribute("data-player") === who.value);
    });
    var tone = "var(--ink2)";
    chips.forEach(function (chip) {
      chip.hidden = chip.getAttribute("data-family") !== family;
      var on = !chip.hidden && chip.getAttribute("data-pick") === source.value;
      chip.setAttribute("aria-pressed", on ? "true" : "false");
      if (on) { tone = "var(--fr-" + chip.getAttribute("data-tone") + ")"; }
    });
    plot.style.setProperty("--tone", tone);
    if (kills) {
      plot.classList.toggle("fr-no-kills", !kills.checked);
      byId("fr-kills-key").hidden = !kills.checked;
    }
    plot.classList.toggle("fr-no-casts", !casts.checked);
  }
  // Every row holds its marks in one band: the zoom widens it and slides it, by two numbers.
  function zoom(low, high) {
    var span = Math.min(whole, Math.max(least, high - low));
    from = Math.min(whole - span, Math.max(0, low));
    to = from + span;
    plot.style.setProperty("--z", whole / span);
    plot.style.setProperty("--o", 100 * from / span);
    plot.classList.toggle("fr-near", span <= 150);
    plot.classList.toggle("fr-close", span <= 60);
    zooms.forEach(function (each) {
      var on = +each.getAttribute("data-from") === from && +each.getAttribute("data-to") === to;
      each.setAttribute("aria-pressed", on ? "true" : "false");
    });
    byId("fr-avant").disabled = from <= 0;
    byId("fr-apres").disabled = to >= whole;
    // What was under the pointer has moved: its tooltip goes.
    document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape" }));
  }
  function slide(by) { zoom(from + by * (to - from) / 2, to + by * (to - from) / 2); }
  // The curve has a strip a second, which carries its number: the script asks for no position.
  function second(event) {
    var strip = document.elementsFromPoint(event.clientX, event.clientY).filter(function (each) {
      return each.hasAttribute("data-second");
    })[0];
    return strip ? +strip.getAttribute("data-second") : null;
  }
  function stop() {
    drag = null;
    plot.classList.remove("fr-drag");
  }

  [pane, who, source, casts].concat(kills || []).forEach(function (each) {
    each.addEventListener("change", apply);
  });
  chips.forEach(function (chip) {
    chip.addEventListener("click", function () {
      var pick = chip.getAttribute("data-pick");
      source.value = source.value === pick ? "" : pick;
      apply();
    });
  });
  zooms.forEach(function (each) {
    each.addEventListener("click", function () {
      zoom(+each.getAttribute("data-from"), +each.getAttribute("data-to"));
    });
  });
  byId("fr-avant").addEventListener("click", function () { slide(-1); });
  byId("fr-apres").addEventListener("click", function () { slide(1); });
  byId("fr-tout").addEventListener("click", function () {
    pane.selectedIndex = 0;
    who.value = who.getAttribute("data-first");
    source.value = "";
    casts.checked = false;
    if (kills) { kills.checked = false; }
    apply();
    zoom(0, whole);
  });
  plot.addEventListener("pointerdown", function (event) {
    if (event.button !== 0 || !event.target.closest(".fr-curve")) { return; }
    var at = second(event);
    if (at === null) { return; }
    event.preventDefault();
    drag = { at: at, to: at };
  });
  document.addEventListener("pointermove", function (event) {
    if (!drag) { return; }
    // No button held: the release was lost, outside the window for one.
    if (event.buttons === 0) { stop(); return; }
    var at = second(event);
    if (at === null || at === drag.to) { return; }
    drag.to = at;
    plot.style.setProperty("--a", Math.min(drag.at, drag.to));
    plot.style.setProperty("--b", Math.max(drag.at, drag.to) + 1);
    plot.classList.add("fr-drag");
  });
  document.addEventListener("pointerup", function () {
    if (!drag) { return; }
    var was = drag;
    stop();
    if (was.to !== was.at) { zoom(Math.min(was.at, was.to), Math.max(was.at, was.to) + 1); }
  });
  document.addEventListener("pointercancel", stop);
  apply();
  zoom(0, whole);

  // A card leads to its own death: its pull, its player and the seconds around it, all written on
  // the link. The way back to the card is there until the timeline is opened by its own tab.
  var deaths = byId("les-morts");
  if (deaths) {
    deaths.addEventListener("click", function (event) {
      var clicked = event.target.closest("a[data-vue]");
      if (!clicked || event.ctrlKey || event.metaKey || event.shiftKey) { return; }
      pane.value = clicked.getAttribute("data-vue");
      who.value = clicked.getAttribute("data-qui");
      source.value = "";
      apply();
      zoom(+clicked.getAttribute("data-debut"), +clicked.getAttribute("data-fin"));
      byId("fr-fiche").hidden = false;
    });
    byId("v-frise").addEventListener("click", function () { byId("fr-fiche").hidden = true; });
  }

  // A night where nobody died has two views, and no other script to show one by the address.
  if (!deaths) {
    var go = function () {
      var named = byId(location.hash.slice(1));
      var on = timeline.contains(named);
      var view = on ? timeline : byId("la-soiree");
      var turned = view.hidden;
      if (turned) { showView(view.id); }
      if (named && named !== view) {
        named.scrollIntoView();
      } else if (turned) {
        window.scrollTo(0, 0);
      }
    };
    window.addEventListener("hashchange", go);
    showView("la-soiree");
    go();
  }
})();
