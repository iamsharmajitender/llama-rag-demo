(function () {
  const seen = new WeakSet();

  function scrollCitedPassage() {
    const pane = document.getElementById("side-view-content");
    const mark = pane && pane.querySelector("mark");
    if (!mark || seen.has(mark)) return;
    seen.add(mark);
    mark.scrollIntoView({ block: "center" });
  }

  new MutationObserver(scrollCitedPassage).observe(document.documentElement, {
    childList: true,
    subtree: true,
  });
})();
