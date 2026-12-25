(function () {
  var shown = null;
  function hide() {
    if (shown) {
      shown.hidden = true;
      shown = null;
    }
  }
  function show(host) {
    var tip = host ? document.getElementById(host.getAttribute("data-tip")) : null;
    if (tip !== shown) {
      hide();
      if (tip) {
        tip.hidden = false;
        shown = tip;
      }
    }
    return tip;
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
    var tip = show(hostOf(event.target));
    if (!tip) {
      return;
    }
    var leftward = event.clientX > window.innerWidth / 2;
    var upward = event.clientY > window.innerHeight / 2;
    tip.classList.remove("foot");
    var x = event.clientX + (leftward ? -14 : 14);
    var y = event.clientY + (upward ? -14 : 14);
    tip.style.left = x + "px";
    tip.style.top = y + "px";
    tip.style.transform =
      "translate(" + slide(x, leftward, "vw") + "," + slide(y, upward, "vh") + ")";
  });
  document.addEventListener("focusin", function (event) {
    var tip = show(hostOf(event.target));
    if (!tip) {
      return;
    }
    tip.style.left = "";
    tip.style.top = "";
    tip.style.transform = "";
    tip.classList.add("foot");
  });
  document.addEventListener("focusout", hide);
  document.addEventListener("keydown", function (event) {
    if (event.key === "Escape") {
      hide();
    }
  });
})();
