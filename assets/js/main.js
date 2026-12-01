// Looping short-form videos: load only when near the viewport, play while visible, pause when not.
(function () {
  var videos = document.querySelectorAll("video.loop[data-src]");
  if (!videos.length) return;
  var reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  function load(v) {
    if (!v.getAttribute("src")) v.src = v.dataset.src;
  }

  if (reduce || !("IntersectionObserver" in window)) {
    videos.forEach(function (v) { load(v); v.controls = true; });
    return;
  }

  var io = new IntersectionObserver(function (entries) {
    entries.forEach(function (e) {
      var v = e.target;
      if (e.isIntersecting) {
        load(v);
        var p = v.play();
        if (p && p.catch) p.catch(function () { v.controls = true; });
      } else if (!v.paused) {
        v.pause();
      }
    });
  }, { rootMargin: "200px 0px" });

  videos.forEach(function (v) { io.observe(v); });
})();
