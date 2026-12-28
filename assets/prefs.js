/* Ahmed Medhat, language and theme preference handling.
   The text lives in English in the HTML; this file swaps it for the
   Arabic, Spanish or French strings in i18n.js and keeps the choice. */
(function () {
  "use strict";

  var DATA = window.AM_I18N || { strings: {}, attrs: {}, ui: {}, meta: {} };
  var LANGS = ["en", "ar", "es", "fr"];
  var root = document.documentElement;
  var store = {
    get: function (k) { try { return localStorage.getItem(k); } catch (e) { return null; } },
    set: function (k, v) { try { localStorage.setItem(k, v); } catch (e) {} }
  };

  var textNodes = [];
  var attrNodes = [];
  var titleEl = document.querySelector("title");
  var descEl = document.querySelector('meta[name="description"]');
  var enTitle = document.title;
  var enDesc = descEl ? descEl.getAttribute("content") : "";

  function norm(s) { return s.replace(/\s+/g, " ").trim(); }

  function collect() {
    var walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT, {
      acceptNode: function (node) {
        var p = node.parentElement;
        if (!p) return NodeFilter.FILTER_REJECT;
        if (/^(SCRIPT|STYLE|TEXTAREA|NOSCRIPT)$/.test(p.tagName)) return NodeFilter.FILTER_REJECT;
        if (p.closest("[data-i18n-skip]")) return NodeFilter.FILTER_REJECT;
        if (!norm(node.nodeValue)) return NodeFilter.FILTER_REJECT;
        return NodeFilter.FILTER_ACCEPT;
      }
    });
    var n;
    while ((n = walker.nextNode())) {
      textNodes.push({ node: n, en: n.nodeValue });
    }
    var els = document.querySelectorAll("[aria-label],[alt],[title],[placeholder]");
    Array.prototype.forEach.call(els, function (el) {
      ["aria-label", "alt", "title", "placeholder"].forEach(function (attr) {
        if (!el.hasAttribute(attr)) return;
        attrNodes.push({ el: el, attr: attr, en: el.getAttribute(attr) });
      });
    });
  }

  function setText(entry, value) {
    var m = entry.en.match(/^(\s*)([\s\S]*?)(\s*)$/);
    entry.node.nodeValue = m[1] + value + m[3];
  }

  /* WhatsApp service links carry a prefilled message in the reader's language */
  function updateWa(lang) {
    var pack = (DATA.wa && (DATA.wa[lang] || DATA.wa.en)) || null;
    if (!pack) return;
    Array.prototype.forEach.call(document.querySelectorAll("[data-wa]"), function (a) {
      var msg = pack[a.getAttribute("data-wa")];
      if (!msg) return;
      a.setAttribute("href", "https://wa.me/201095184355?text=" + encodeURIComponent(msg));
    });
  }

  function langPack(lang) { return lang === "en" ? null : DATA.strings[lang] || null; }
  function attrPack(lang) { return lang === "en" ? null : DATA.attrs[lang] || null; }

  function applyLang(lang, announce) {
    if (LANGS.indexOf(lang) < 0) lang = "en";
    var y = window.scrollY;
    var prevBehavior = root.style.scrollBehavior;
    root.style.scrollBehavior = "auto";

    var pack = langPack(lang);
    var attrs = attrPack(lang);

    textNodes.forEach(function (entry) {
      var out = pack ? pack[norm(entry.en)] : null;
      setText(entry, out || norm(entry.en));
    });

    attrNodes.forEach(function (entry) {
      var out = attrs ? attrs[norm(entry.en)] : null;
      entry.el.setAttribute(entry.attr, out || entry.en);
    });

    updateWa(lang);

    var meta = DATA.meta[lang];
    document.title = meta && meta.title ? meta.title : enTitle;
    if (descEl) descEl.setAttribute("content", meta && meta.description ? meta.description : enDesc);

    root.lang = lang;
    if (lang === "ar") root.dir = "rtl"; else root.removeAttribute("dir");
    root.setAttribute("data-lang", lang);

    var ui = DATA.ui[lang] || DATA.ui.en;
    var langGroup = document.querySelector(".lang-switch");
    var prefsGroup = document.querySelector(".prefs");
    if (langGroup) langGroup.setAttribute("aria-label", ui.langGroup);
    if (prefsGroup) prefsGroup.setAttribute("aria-label", ui.displayGroup);

    Array.prototype.forEach.call(document.querySelectorAll(".lang-switch .seg-btn"), function (btn) {
      var on = btn.getAttribute("data-lang") === lang;
      btn.setAttribute("aria-pressed", on ? "true" : "false");
      btn.classList.toggle("is-active", on);
    });

    syncThemeLabels();

    root.style.scrollBehavior = prevBehavior;
    window.scrollTo(0, y);

    if (announce) {
      var status = document.getElementById("prefs-status");
      if (status) status.textContent = ui.langStatus;
    }
    store.set("am-lang", lang);
    window.AM_UI.lang = lang;
  }

  /* ---------- theme ---------- */

  function currentTheme() {
    var t = root.getAttribute("data-theme");
    return t === "dark" ? "dark" : "light";
  }

  function syncThemeLabels() {
    var ui = DATA.ui[root.getAttribute("data-lang") || root.lang] || DATA.ui.en;
    var btn = document.getElementById("theme-toggle");
    if (!btn) return;
    btn.setAttribute("aria-label", currentTheme() === "dark" ? ui.themeLight : ui.themeDark);
    btn.setAttribute("aria-pressed", currentTheme() === "dark" ? "true" : "false");
    var themeMeta = document.querySelector('meta[name="theme-color"]');
    if (themeMeta) themeMeta.setAttribute("content", currentTheme() === "dark" ? "#0c1519" : "#0E1A21");
  }

  function applyTheme(theme, announce) {
    root.setAttribute("data-theme", theme);
    syncThemeLabels();
    store.set("am-theme", theme);
    if (announce) {
      var ui = DATA.ui[root.getAttribute("data-lang") || root.lang] || DATA.ui.en;
      var status = document.getElementById("prefs-status");
      if (status) status.textContent = theme === "dark" ? ui.themeOn : ui.themeOff;
    }
  }

  function init() {
    collect();
    window.AM_UI = {
      lang: "en",
      navLabel: function (open) {
        var ui = DATA.ui[root.getAttribute("data-lang") || root.lang] || DATA.ui.en;
        return open ? ui.close : ui.open;
      }
    };

    var lang = root.lang;
    if (LANGS.indexOf(lang) < 0) lang = store.get("am-lang") || "en";
    applyLang(lang, false);

    var theme = root.getAttribute("data-theme");
    if (theme !== "dark" && theme !== "light") {
      var saved = store.get("am-theme");
      if (saved === "dark" || saved === "light") theme = saved;
      else theme = window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
    }
    applyTheme(theme, false);

    Array.prototype.forEach.call(document.querySelectorAll(".lang-switch .seg-btn"), function (btn) {
      btn.addEventListener("click", function () {
        applyLang(btn.getAttribute("data-lang"), true);
      });
    });

    var themeBtn = document.getElementById("theme-toggle");
    if (themeBtn) {
      themeBtn.addEventListener("click", function () {
        applyTheme(currentTheme() === "dark" ? "light" : "dark", true);
      });
    }

    if (window.matchMedia) {
      var mq = window.matchMedia("(prefers-color-scheme: dark)");
      var onChange = function (e) {
        if (store.get("am-theme")) return;
        applyTheme(e.matches ? "dark" : "light", false);
      };
      if (mq.addEventListener) mq.addEventListener("change", onChange);
      else if (mq.addListener) mq.addListener(onChange);
    }
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
