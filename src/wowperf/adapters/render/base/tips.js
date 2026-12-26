(function () {
  var box = document.querySelector(".tips");
  var shown = [];
  var named = null;
  function hide() {
    shown.forEach(function (tip) {
      tip.hidden = true;
    });
    shown = [];
    named = null;
  }
  // A host names one panel or several, which the box stacks in the order named.
  function show(host) {
    var names = host ? host.getAttribute("data-tip") : null;
    if (names !== named) {
      hide();
      named = names;
      (names || "").split(" ").forEach(function (name, place) {
        var tip = document.getElementById(name);
        if (tip) {
          tip.hidden = false;
          tip.style.order = place;
          shown.push(tip);
        }
      });
    }
    return shown.length > 0;
  }
  function hostOf(target) {
    return target && target.closest ? target.closest("[data-tip]") : null;
  }
  // In translate(), 100% is the tooltip's own size: one too big for its side of the pointer
  // slides back into the window, and nothing is measured.
  function slide(at, before, side) {
    return before
      ? "max(-100%," + -at + "px)"
      : "min(0px,100" + side + " - " + at + "px - 100%)";
  }
  document.addEventListener("pointermove", function (event) {
    if (!show(hostOf(event.target))) {
      return;
    }
    var leftward = event.clientX > window.innerWidth / 2;
    var upward = event.clientY > window.innerHeight / 2;
    box.classList.remove("foot");
    var x = event.clientX + (leftward ? -14 : 14);
    var y = event.clientY + (upward ? -14 : 14);
    box.style.left = x + "px";
    box.style.top = y + "px";
    box.style.transform =
      "translate(" + slide(x, leftward, "vw") + "," + slide(y, upward, "vh") + ")";
  });
  document.addEventListener("focusin", function (event) {
    if (!show(hostOf(event.target))) {
      return;
    }
    box.style.left = "";
    box.style.top = "";
    box.style.transform = "";
    box.classList.add("foot");
  });
  document.addEventListener("focusout", hide);
  document.addEventListener("keydown", function (event) {
    if (event.key === "Escape") {
      hide();
    }
  });
})();
