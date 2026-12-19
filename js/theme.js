(function () {
  var root = document.documentElement;
  var button = document.querySelector("[data-theme-toggle]");
  var meta = document.querySelector('meta[name="theme-color"]');
  var colors = { light: "#f7f7f5", dark: "#141614" };

  function systemTheme() {
    return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  }

  function storedTheme() {
    try {
      var value = localStorage.getItem("theme");
      return value === "light" || value === "dark" ? value : null;
    } catch (error) {
      return null;
    }
  }

  function apply(theme, persist) {
    root.setAttribute("data-theme", theme);
    root.style.colorScheme = theme;
    if (meta) meta.setAttribute("content", colors[theme]);
    if (button) {
      var next = theme === "dark" ? "light" : "dark";
      button.setAttribute("aria-pressed", theme === "dark" ? "true" : "false");
      button.setAttribute("aria-label", "Switch to " + next + " theme");
    }
    if (persist) {
      try {
        localStorage.setItem("theme", theme);
      } catch (error) {
        /* Private mode can block storage; the choice still applies this visit. */
      }
    }
  }

  if (button) {
    button.addEventListener("click", function () {
      var current = root.getAttribute("data-theme") === "dark" ? "dark" : "light";
      apply(current === "dark" ? "light" : "dark", true);
    });
  }

  var media = window.matchMedia("(prefers-color-scheme: dark)");
  function followSystem() {
    if (!storedTheme()) apply(systemTheme(), false);
  }
  if (media.addEventListener) media.addEventListener("change", followSystem);
  else if (media.addListener) media.addListener(followSystem);

  apply(storedTheme() || root.getAttribute("data-theme") || systemTheme(), false);

  /* Mark the section in view in the header nav (same-page links only).
     Pick the section occupying the most of the viewport below the header.
     An IntersectionObserver band misses the last section: at the page
     bottom Contact can fill most of the screen without ever crossing a
     band near the top, so Publications stayed lit. */
  var navLinks = document.querySelectorAll('.nav a[href^="#"]');
  if (navLinks.length) {
    var sections = [];
    navLinks.forEach(function (link) {
      var section = document.getElementById(link.getAttribute("href").slice(1));
      if (section) sections.push({ link: link, section: section });
    });
    var header = document.querySelector(".site-header");
    var ticking = false;
    function updateCurrent() {
      ticking = false;
      var top = header ? header.offsetHeight : 0;
      var bottom = window.innerHeight;
      var best = null;
      var bestVisible = 0;
      sections.forEach(function (item) {
        var rect = item.section.getBoundingClientRect();
        var visible = Math.min(rect.bottom, bottom) - Math.max(rect.top, top);
        if (visible > bestVisible) {
          bestVisible = visible;
          best = item;
        }
      });
      /* At the very bottom the last section is current even if a taller
         section above still shows more pixels. */
      var doc = document.documentElement;
      if (sections.length &&
          window.scrollY + window.innerHeight >= doc.scrollHeight - 2) {
        best = sections[sections.length - 1];
      }
      sections.forEach(function (item) {
        if (item === best) item.link.setAttribute("aria-current", "location");
        else item.link.removeAttribute("aria-current");
      });
    }
    function requestUpdate() {
      if (!ticking) {
        ticking = true;
        window.requestAnimationFrame(updateCurrent);
      }
    }
    window.addEventListener("scroll", requestUpdate, { passive: true });
    window.addEventListener("resize", requestUpdate);
    updateCurrent();
  }
})();
