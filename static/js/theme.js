// Light/dark theme manager saved in localStorage
(function () {
    var STORAGE_KEY = "uptti-theme";

    function getPreferredTheme() {
        var saved = localStorage.getItem(STORAGE_KEY);
        if (saved === "light" || saved === "dark") {
            return saved;
        }
        return window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches
            ? "dark"
            : "light";
    }

    function swapThemeImages(theme) {
        var images = document.querySelectorAll("img[data-theme-src-light][data-theme-src-dark]");
        images.forEach(function (img) {
            var nextSrc = theme === "dark" ? img.dataset.themeSrcDark : img.dataset.themeSrcLight;
            if (img.getAttribute("src") !== nextSrc) {
                img.setAttribute("src", nextSrc);
            }
        });
    }

    function applyTheme(theme) {
        document.documentElement.setAttribute("data-theme", theme);
        swapThemeImages(theme);

        var btn = document.getElementById("theme-toggle");
        if (btn) {
            var isDark = theme === "dark";
            btn.setAttribute("aria-pressed", String(isDark));
            btn.setAttribute("aria-label", isDark ? "Switch to light mode" : "Switch to dark mode");
            btn.setAttribute("title", isDark ? "Switch to light mode" : "Switch to dark mode");
        }
    }

    document.addEventListener("DOMContentLoaded", function () {
        applyTheme(getPreferredTheme());

        var btn = document.getElementById("theme-toggle");
        if (btn) {
            btn.addEventListener("click", function () {
                var current = document.documentElement.getAttribute("data-theme") === "dark" ? "dark" : "light";
                var next = current === "dark" ? "light" : "dark";
                localStorage.setItem(STORAGE_KEY, next);
                applyTheme(next);
            });
        }
    });
})();
