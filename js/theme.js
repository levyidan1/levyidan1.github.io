(function () {
  var root = document.documentElement;
  var button = document.querySelector("[data-theme-toggle]");
  var meta = document.querySelector('meta[name="theme-color"]');
  var colors = { light: "#f6f4ef", dark: "#141614" };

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
    root.classList.add("theme-switching");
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
    window.requestAnimationFrame(function () {
      root.classList.remove("theme-switching");
    });
  }

  if (button) {
    button.addEventListener("click", function () {
      var current = root.getAttribute("data-theme") === "dark" ? "dark" : "light";
      apply(current === "dark" ? "light" : "dark", true);
    });
  }

  document.querySelectorAll(".menu").forEach(function (menu) {
    menu.querySelectorAll("a").forEach(function (link) {
      link.addEventListener("click", function () {
        menu.removeAttribute("open");
      });
    });
  });

  var media = window.matchMedia("(prefers-color-scheme: dark)");
  function followSystem() {
    if (!storedTheme()) apply(systemTheme(), false);
  }
  if (media.addEventListener) media.addEventListener("change", followSystem);
  else if (media.addListener) media.addListener(followSystem);

  apply(storedTheme() || root.getAttribute("data-theme") || systemTheme(), false);
})();
