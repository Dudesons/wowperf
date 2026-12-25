// Read the page's own file again once nobody has touched it for a while: the pull that just ended
// is then on it. The browser keeps the height and the card shown.
(function () {
  var QUIET = 15000;
  var timer;
  function wait() {
    clearTimeout(timer);
    timer = setTimeout(function () { location.reload(); }, QUIET);
  }
  ["mousemove", "mousedown", "wheel", "scroll", "touchstart", "touchmove", "keydown"].forEach(
    function (gesture) {
      document.addEventListener(gesture, wait, { capture: true, passive: true });
    }
  );
  wait();
})();
