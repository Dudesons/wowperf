// The views of the page, one on screen at a time. A tab of the bar names its view by its address.
// A click may leave the pointer over what is gone: its tooltip goes with it, as on Escape.
var showView = function (id) {
  [].slice.call(document.querySelectorAll(".nav a")).forEach(function (tab) {
    var name = tab.getAttribute("href").slice(1);
    document.getElementById(name).hidden = name !== id;
    if (name === id) {
      tab.setAttribute("aria-current", "page");
    } else {
      tab.removeAttribute("aria-current");
    }
  });
  document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape" }));
};
