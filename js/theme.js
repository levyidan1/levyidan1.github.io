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

  /* Mark the section in view in the header nav (same-page links only). */
  var navLinks = document.querySelectorAll('.nav a[href^="#"]');
  if ("IntersectionObserver" in window && navLinks.length) {
    var byId = {};
    navLinks.forEach(function (link) {
      byId[link.getAttribute("href").slice(1)] = link;
    });
    var observer = new IntersectionObserver(
      function (entries) {
        entries.forEach(function (entry) {
          if (!entry.isIntersecting) return;
          navLinks.forEach(function (link) {
            link.removeAttribute("aria-current");
          });
          var link = byId[entry.target.id];
          if (link) link.setAttribute("aria-current", "location");
        });
      },
      { rootMargin: "-40% 0px -55% 0px" }
    );
    Object.keys(byId).forEach(function (id) {
      var section = document.getElementById(id);
      if (section) observer.observe(section);
    });
  }
})();
