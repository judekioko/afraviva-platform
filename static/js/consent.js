/* AfraViva cookie consent, for advertising tags only.
 *
 * Loads the Meta Pixel and/or the Google tag (Google Ads / Analytics) ONLY
 * after the visitor presses "Accept" in the banner. Nothing loads and no
 * banner shows while no tag ID is configured. IDs come from this script's
 * data-meta-pixel / data-google-tag attributes (the Django sites fill them
 * from the META_PIXEL_ID / GOOGLE_TAG_ID settings), or from DEFAULTS below
 * (used on homes.afraviva.com, whose copy is assets/js/consent.js).
 *
 * The choice is kept in localStorage ("afraviva-consent") for 12 months, then
 * asked again. Any element with a data-consent-settings attribute (the
 * "Cookie settings" link in the footers) reopens the banner so visitors can
 * change their mind. Add ?consent-preview=1 to any URL to see the banner
 * without any tag configured (nothing is loaded in preview).
 */
(function () {
  "use strict";
  var DEFAULTS = { metaPixel: "", googleTag: "" };
  var KEY = "afraviva-consent";
  var VERSION = 1;
  var MAX_AGE_DAYS = 365;

  var script = document.currentScript;
  function attr(name) { return (script && script.getAttribute(name)) || ""; }
  var cfg = {
    meta: (attr("data-meta-pixel") || DEFAULTS.metaPixel).trim(),
    google: (attr("data-google-tag") || DEFAULTS.googleTag).trim(),
    privacy: attr("data-privacy-url") || "https://afraviva.com/privacy/"
  };
  var preview = /[?&]consent-preview=1\b/.test(location.search);
  var hasTags = !!(cfg.meta || cfg.google);
  var loaded = false;

  function read() {
    try {
      var c = JSON.parse(localStorage.getItem(KEY) || "null");
      if (c && c.v === VERSION && (Date.now() - new Date(c.at).getTime()) < MAX_AGE_DAYS * 864e5) return c;
    } catch (e) {}
    return null;
  }
  function save(marketing) {
    try { localStorage.setItem(KEY, JSON.stringify({ v: VERSION, marketing: marketing, at: new Date().toISOString() })); } catch (e) {}
  }

  function addScript(src) {
    var s = document.createElement("script");
    s.async = true;
    s.src = src;
    document.head.appendChild(s);
  }

  function loadTags() {
    if (loaded || !hasTags || preview) return;
    loaded = true;
    if (cfg.google) {
      window.dataLayer = window.dataLayer || [];
      window.gtag = function () { window.dataLayer.push(arguments); };
      window.gtag("js", new Date());
      window.gtag("config", cfg.google);
      addScript("https://www.googletagmanager.com/gtag/js?id=" + encodeURIComponent(cfg.google));
    }
    if (cfg.meta) {
      var fbq = window.fbq = function () {
        fbq.callMethod ? fbq.callMethod.apply(fbq, arguments) : fbq.queue.push(arguments);
      };
      if (!window._fbq) window._fbq = fbq;
      fbq.push = fbq; fbq.loaded = true; fbq.version = "2.0"; fbq.queue = [];
      fbq("init", cfg.meta);
      fbq("track", "PageView");
      addScript("https://connect.facebook.net/en_US/fbevents.js");
    }
  }

  // Removes cookies the ad tags set, after a visitor withdraws consent.
  function clearTagCookies() {
    var parts = location.hostname.split(".");
    var domains = ["", location.hostname];
    for (var i = 1; i < parts.length - 1; i++) domains.push("." + parts.slice(i).join("."));
    document.cookie.split(";").forEach(function (c) {
      var name = c.split("=")[0].trim();
      if (!/^(_ga|_gid|_gat|_gcl|_fbp|_fbc)/.test(name)) return;
      domains.forEach(function (d) {
        document.cookie = name + "=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/" + (d ? "; domain=" + d : "");
      });
    });
  }

  var banner = null;
  function css() {
    if (document.getElementById("afv-consent-css")) return;
    var st = document.createElement("style");
    st.id = "afv-consent-css";
    st.textContent =
      ".afv-consent{position:fixed;left:16px;right:16px;bottom:16px;z-index:2147483000;max-width:560px;margin:0 auto;" +
      "background:#1B2F26;color:#FBF9F2;border:1px solid rgba(251,249,242,.18);border-radius:10px;padding:18px 20px;" +
      "box-shadow:0 10px 40px rgba(0,0,0,.35);font:14px/1.5 system-ui,-apple-system,'Segoe UI',Roboto,sans-serif}" +
      ".afv-consent h2{margin:0 0 6px;font-size:16px;font-weight:600;color:#FBF9F2}" +
      ".afv-consent p{margin:0 0 14px;color:rgba(251,249,242,.85)}" +
      ".afv-consent a{color:#E0B97A;text-decoration:underline}" +
      ".afv-consent .afv-row{display:flex;gap:10px;flex-wrap:wrap}" +
      ".afv-consent button{flex:1 1 140px;padding:10px 14px;border-radius:6px;font:600 14px/1.2 inherit;cursor:pointer;" +
      "border:1px solid #B98A46}" +
      ".afv-consent .afv-yes{background:#B98A46;color:#1B2F26}" +
      ".afv-consent .afv-no{background:transparent;color:#FBF9F2}" +
      ".afv-consent button:focus-visible{outline:2px solid #FBF9F2;outline-offset:2px}";
    document.head.appendChild(st);
  }

  function close() {
    if (banner) { banner.remove(); banner = null; }
  }

  function choose(marketing) {
    var before = read();
    save(marketing);
    close();
    if (marketing) {
      loadTags();
    } else if (before && before.marketing) {
      clearTagCookies();
      if (loaded) location.reload();  // tags already running in this page can't be unloaded
    }
  }

  function open() {
    if (banner) return;
    css();
    banner = document.createElement("div");
    banner.className = "afv-consent";
    banner.setAttribute("role", "dialog");
    banner.setAttribute("aria-labelledby", "afv-consent-title");
    banner.innerHTML =
      '<h2 id="afv-consent-title">Cookies for our adverts</h2>' +
      "<p>With your permission we use advertising cookies from Meta (Facebook, Instagram) and Google to see " +
      "which of our adverts work and to show them to people who may be interested. They stay off unless you " +
      'accept, and you can change your mind any time under “Cookie settings” at the bottom of the page. ' +
      '<a href="' + cfg.privacy + '#cookies">Privacy policy</a></p>' +
      '<div class="afv-row"><button type="button" class="afv-no">Decline</button>' +
      '<button type="button" class="afv-yes">Accept</button></div>';
    banner.querySelector(".afv-yes").addEventListener("click", function () { choose(true); });
    banner.querySelector(".afv-no").addEventListener("click", function () { choose(false); });
    document.body.appendChild(banner);
  }

  window.afravivaConsent = {
    open: open,
    marketingAllowed: function () { var c = read(); return !!(c && c.marketing); },
    // Tells the ad tags about an enquiry, if the visitor accepted them.
    lead: function () {
      if (!loaded) return;
      if (window.fbq) window.fbq("track", "Lead");
      if (window.gtag) window.gtag("event", "generate_lead");
    }
  };

  // Delegated, so "Cookie settings" links added later (the Homes footer is
  // injected by script) work too. They start hidden; the class on <html>
  // shows them once there is something to consent to.
  document.addEventListener("click", function (e) {
    var link = e.target.closest && e.target.closest("[data-consent-settings]");
    if (link) { e.preventDefault(); open(); }
  });

  function init() {
    if (!hasTags && !preview) return;
    css();
    var st = document.getElementById("afv-consent-css");
    st.textContent += "html.afv-consent-on [data-consent-settings]{display:inline !important}";
    document.documentElement.classList.add("afv-consent-on");
    var choice = read();
    if (choice && choice.marketing && !preview) loadTags();
    else if (!choice || preview) open();
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
