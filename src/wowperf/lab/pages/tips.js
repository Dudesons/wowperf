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
  document.addEventListener("pointermove", function (event) {
    var tip = show(hostOf(event.target));
    if (!tip) {
      return;
    }
    var leftward = event.clientX > window.innerWidth / 2;
    var upward = event.clientY > window.innerHeight / 2;
    tip.classList.remove("foot");
    tip.style.left = event.clientX + (leftward ? -14 : 14) + "px";
    tip.style.top = event.clientY + (upward ? -14 : 14) + "px";
    tip.style.transform =
      "translate(" + (leftward ? "-100%" : "0") + "," + (upward ? "-100%" : "0") + ")";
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
