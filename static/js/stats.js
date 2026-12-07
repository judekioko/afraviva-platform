/* AfraViva visitor stats — cookieless, anonymous page counts.
 *
 * Sends one small ping per page to /stats/hit (or the URL in this script's
 * data-endpoint attribute): the page path, where this visit came from
 * (utm_* tags on ad links, or the referring site) and nothing else. No
 * cookies, no IDs, no fingerprinting. The source is remembered in
 * sessionStorage for the rest of the visit only, so an enquiry made a few
 * pages later is still credited to the ad or site that brought the visitor.
 * Browsers that send Do Not Track or Global Privacy Control are not counted.
 *
 * The same file is used on homes.afraviva.com (assets/js/stats.js there).
 */
(function () {
  "use strict";
  var script = document.currentScript;
  var endpoint = (script && script.getAttribute("data-endpoint")) || "/stats/hit";
  var optedOut = navigator.doNotTrack === "1" || window.doNotTrack === "1" || navigator.globalPrivacyControl === true;
  var KEY = "afraviva-visit-source";

  var params = new URLSearchParams(location.search);
  var refHost = "";
  try { refHost = document.referrer ? new URL(document.referrer).hostname : ""; } catch (e) {}
  var stored = null;
  try { stored = JSON.parse(sessionStorage.getItem(KEY) || "null"); } catch (e) {}

  // A new visit starts when someone arrives from an ad link (utm/gclid/fbclid
  // tags) or from another site, or opens the first page of this tab. Typing
  // an address, reloading, or moving between our own pages keeps the visit's
  // original source, so an enquiry is credited to whatever brought them.
  var src = null;
  var utm = params.get("utm_source");
  var adTag = utm || params.get("gclid") || params.get("fbclid");
  if (adTag) {
    var tagKey = adTag + "|" + (params.get("utm_campaign") || "");
    if (!stored || stored.t !== tagKey) {
      src = {
        s: utm || (params.get("gclid") ? "google" : "facebook"),
        m: params.get("utm_medium") || (params.get("gclid") ? "cpc" : ""),
        c: params.get("utm_campaign") || "",
        t: tagKey
      };
    }
  } else if (refHost && refHost !== location.hostname) {
    if (!stored || stored.r !== refHost) src = { s: refHost, m: "", c: "", r: refHost };
  } else if (!stored) {
    src = { s: "direct", m: "", c: "" };
  }
  var isEntry = !!src;
  if (src) { try { sessionStorage.setItem(KEY, JSON.stringify(src)); } catch (e) {} }
  src = src || stored || { s: "direct", m: "", c: "" };

  function send(kind, entry) {
    if (optedOut) return;
    var body = JSON.stringify({ k: kind, e: entry ? 1 : 0, p: location.pathname, s: src.s, m: src.m, c: src.c });
    try {
      if (navigator.sendBeacon && navigator.sendBeacon(endpoint, new Blob([body], { type: "text/plain" }))) return;
    } catch (e) {}
    try {
      fetch(endpoint, { method: "POST", body: body, keepalive: true, mode: "no-cors", credentials: "omit",
        headers: { "Content-Type": "text/plain" } });
    } catch (e) {}
  }

  function lead() {
    if (window.afravivaConsent) window.afravivaConsent.lead();
  }

  window.afravivaStats = {
    track: function (kind) {
      send(kind, false);
      if (kind === "whatsapp") lead();
    },
    cameFrom: function () { return [src.s, src.m, src.c].join("|"); }
  };

  send("view", isEntry);

  // WhatsApp links anywhere on the page count as WhatsApp enquiries.
  document.addEventListener("click", function (e) {
    var a = e.target.closest && e.target.closest('a[href*="wa.me/"], a[href*="api.whatsapp.com/"], a[href*="whatsapp.com/send"]');
    if (a) window.afravivaStats.track("whatsapp");
  }, true);

  // Enquiry forms (HTMX): send the visit's source along with the form, and
  // tell the ad tags about the lead once the form is accepted.
  document.addEventListener("htmx:configRequest", function (e) {
    if (/\/enquiries\//.test(e.detail.path)) e.detail.parameters.came_from = window.afravivaStats.cameFrom();
  });
  document.addEventListener("htmx:afterRequest", function (e) {
    var path = e.detail.pathInfo && e.detail.pathInfo.requestPath;
    if (e.detail.successful && path && /\/enquiries\//.test(path) && e.detail.requestConfig && e.detail.requestConfig.verb === "post") lead();
  });
})();
