(function () {
  var byId = function (id) { return document.getElementById(id); };
  var all = function (what) { return [].slice.call(document.querySelectorAll(what)); };
  var night = byId("la-soiree");
  var deaths = byId("les-morts");
  // A night being followed has no timeline.
  var timeline = byId("la-frise");
  var rows = all("[data-mort]");
  var heads = all(".pl");
  var buttons = all(".tbs button");
  var fields = ["type", "joueur", "sort", "phase"];
  // A boss that names no phase has no list of them.
  var lists = ["joueur", "sort", "phase"].filter(function (field) { return byId("f-" + field); });
  var only = {};
  var open = null;
  var from = null;

  function link(row) { return row.querySelector("a"); }
  function card(row) { return byId("mort-" + row.getAttribute("data-mort")); }
  function shown() { return rows.filter(function (row) { return !row.hidden; }); }
  function fits(row, but) {
    return fields.every(function (field) {
      return field === but || !only[field] || row.getAttribute("data-" + field) === only[field];
    });
  }
  // Whether choosing `value` for `field` would leave a death, the other choices kept.
  function leaves(field, value) {
    return rows.some(function (row) {
      return row.getAttribute("data-" + field) === value && fits(row, field);
    });
  }
  function pick(row) {
    if (open) {
      card(open).hidden = true;
      link(open).removeAttribute("aria-current");
    }
    open = row;
    if (open) {
      card(open).hidden = false;
      link(open).setAttribute("aria-current", "true");
      if (!deaths.hidden) { open.scrollIntoView({ block: "nearest" }); }
    }
    var list = shown();
    var at = list.indexOf(open);
    byId("f-avant").disabled = at < 1;
    byId("f-apres").disabled = at < 0 || at === list.length - 1;
  }
  // Show the deaths that fit what is chosen, and keep the open card where it is one of them.
  function apply() {
    rows.forEach(function (row) { row.hidden = !fits(row); });
    heads.forEach(function (head) {
      head.hidden = !shown().some(function (row) {
        return row.getAttribute("data-pull") === head.getAttribute("data-pull");
      });
    });
    buttons.forEach(function (button) {
      var type = button.getAttribute("data-type");
      button.setAttribute("aria-pressed", only.type === type ? "true" : "false");
      button.disabled = !leaves("type", type);
    });
    lists.forEach(function (field) {
      byId("f-" + field).value = only[field] || "";
      [].slice.call(byId("f-" + field).options).forEach(function (option) {
        option.disabled = !!option.value && !leaves(field, option.value);
      });
    });
    var any = fields.some(function (field) { return only[field]; });
    byId("f-tout").hidden = !any;
    deaths.classList.toggle("filtre", any);
    pick(open && !open.hidden ? open : shown()[0]);
  }
  // Put a card's address in place of the one there. replaceState fires no hashchange, so the page
  // does not move, and the focus stays where it was.
  function address(row) {
    if (row) { history.replaceState(null, "", "#mort-" + row.getAttribute("data-mort")); }
  }
  // A choice may close the card the address names, so the address is written after it. Not in
  // apply(): go() calls apply() while the address already names the card it is about to open.
  function settle() {
    apply();
    address(open);
  }
  function choose(field, value) {
    only[field] = value;
    settle();
  }
  // The view a card was opened from is the one its link goes back to.
  function forget(link) {
    if (from) { from.classList.remove("vu"); }
    from = link || null;
    if (timeline) {
      byId("f-frise").hidden = !timeline.contains(from);
      byId("f-soiree").hidden = timeline.contains(from);
    }
  }
  // A click with one of these keys opens another tab, and changes nothing in this one.
  function elsewhere(event) { return event.ctrlKey || event.metaKey || event.shiftKey; }
  // Open the folded list of a card at one of its rows, and mark that row alone. An address that
  // names a row gives it the focus, which is given back: its panels would sit over the rows.
  var marked = null;
  function mark(row) {
    if (marked) { marked.classList.remove("ici"); }
    marked = row;
    marked.closest("details").open = true;
    marked.scrollIntoView();
    marked.classList.add("ici");
    marked.blur();
  }
  // The address says what is on screen: a card, a row of its events, the deaths, the timeline, or
  // the night.
  function go() {
    var id = location.hash.slice(1);
    var named = byId(id);
    var row = rows.filter(function (each) { return card(each).contains(named); })[0];
    var home = timeline && timeline.contains(named) ? timeline : night;
    if (row || id === "les-morts") {
      showView("les-morts");
      if (row && row.hidden) { only = {}; apply(); }
      pick(row || open);
      if (row && named.closest("details")) {
        mark(named);
      } else if (row && window.matchMedia("(max-width:860px)").matches) {
        // On a narrow screen the card is under the list, not beside it.
        byId("f-avant").scrollIntoView();
      } else {
        window.scrollTo(0, 0);
      }
    } else if (home.hidden) {
      showView(home.id);
      // The link may sit in a part that is no longer shown: there is nothing to scroll to.
      if (home.contains(from) && !from.closest("[hidden]")) {
        from.scrollIntoView({ block: "center" });
        from.classList.add("vu");
      } else {
        // The address may name a part of the view, which could not be scrolled to while hidden.
        if (named && named !== home && home.contains(named)) {
          named.scrollIntoView();
        } else {
          window.scrollTo(0, 0);
        }
      }
    }
  }
  function step(by) {
    var next = shown()[shown().indexOf(open) + by];
    // Not location.replace: a fragment navigation drops the focus, and a step button pressed
    // from the keyboard would work once.
    if (next) {
      address(next);
      go();
    }
  }
  // A link of the night or of the timeline that leads to the deaths.
  function leave(event) {
    var clicked = event.target.closest("a[href='#les-morts']:not(#fr-fiche),a[href^='#mort-']");
    if (!clicked || elsewhere(event)) { return; }
    forget(clicked);
    if (clicked.getAttribute("href") === "#les-morts") {
      fields.forEach(function (field) {
        only[field] = clicked.getAttribute("data-only-" + field);
      });
      pick(null);
      apply();
    }
  }
  night.addEventListener("click", leave);
  if (timeline) { timeline.addEventListener("click", leave); }
  // A card's own link to the timeline is that of its death there, followed the other way: it is
  // lit, and the card offers the way back to it. The timeline's script sets what it shows.
  deaths.addEventListener("click", function (event) {
    var clicked = event.target.closest("a[data-vue]");
    if (!clicked || elsewhere(event)) { return; }
    var pane = timeline.querySelector("[data-pane='" + clicked.getAttribute("data-vue") + "']");
    forget(pane.querySelector(
      ".fr-name[href='#mort-" + open.getAttribute("data-mort") + "']"
    ));
  });
  // The tab says every death, so it opens them all, and no link of the night is left from.
  byId("v-morts").addEventListener("click", function (event) {
    if (elsewhere(event)) { return; }
    forget();
    only = {};
    apply();
  });
  buttons.forEach(function (button) {
    button.addEventListener("click", function () {
      var type = button.getAttribute("data-type");
      choose("type", only.type === type ? "" : type);
    });
  });
  lists.forEach(function (field) {
    byId("f-" + field).addEventListener("change", function (event) {
      choose(field, event.target.value);
    });
  });
  byId("f-tout").addEventListener("click", function () {
    only = {};
    settle();
  });
  // A row lights the point of its moment on the curve, and a press the bar of its window: both
  // are drawn already.
  var lit = [];
  function light(row) {
    lit.forEach(function (each) { each.classList.remove("lu"); });
    lit = !row ? [] : [
      byId(row.getAttribute("data-moment")), byId(row.getAttribute("data-window"))
    ].filter(Boolean);
    lit.forEach(function (each) { each.classList.add("lu"); });
  }
  ["pointerover", "focusin"].forEach(function (kind) {
    deaths.addEventListener(kind, function (event) {
      light(event.target.closest("tr[data-moment]"));
    });
  });
  ["pointerleave", "focusout"].forEach(function (kind) {
    deaths.addEventListener(kind, function () { light(null); });
  });
  // A point of the curve opens the folded list at the first of its rows. It does not follow its
  // own address: what the page names stays the card, in a tab opened on a row too. It gives the
  // focus back, which hides its panels: they would sit at the foot of the window, over the rows.
  deaths.addEventListener("click", function (event) {
    var point = event.target.closest("a.at");
    if (!point || elsewhere(event)) { return; }
    event.preventDefault();
    mark(byId(point.getAttribute("href").slice(1)));
    address(open);
    point.blur();
  });
  byId("f-avant").addEventListener("click", function () { step(-1); });
  byId("f-apres").addEventListener("click", function () { step(1); });
  document.addEventListener("keydown", function (event) {
    if (deaths.hidden || event.altKey || event.ctrlKey || event.metaKey) { return; }
    if (event.target.tagName === "SELECT") { return; }
    if (event.key === "ArrowLeft") { step(-1); }
    if (event.key === "ArrowRight") { step(1); }
  });
  // Where the address names no card, write the open one's. Not in go(), which also runs while the
  // page loads: the browser then scrolls to the address it finds, and to a card it would leave
  // the title and the choices off screen.
  window.addEventListener("hashchange", function () {
    go();
    if (!deaths.hidden) { address(open); }
  });
  // While the page loads, the browser gives the row its focus after go() has run.
  window.addEventListener("load", function () {
    if (marked) { marked.blur(); }
  });
  all(".mort").forEach(function (each) { each.hidden = true; });
  showView("la-soiree");
  apply();
  go();
})();
