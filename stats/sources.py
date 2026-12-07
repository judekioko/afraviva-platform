"""Turns raw referrer hosts and utm_* values into tidy, comparable labels."""

import re
from urllib.parse import urlsplit

# Sites whose visits are counted. Origin header host -> label shown in the admin.
SITES = {
    "afraviva.com": "afraviva.com",
    "www.afraviva.com": "afraviva.com",
    "afravivamedia.com": "afravivamedia.com",
    "www.afravivamedia.com": "afravivamedia.com",
    "media.afraviva.com": "afravivamedia.com",
    "farms.afraviva.com": "farms.afraviva.com",
    "homes.afraviva.com": "homes.afraviva.com",
}
DEV_HOSTS = {"localhost", "127.0.0.1"}

_KNOWN = [
    (r"(^|\.)google\.", "google"),
    (r"(^|\.)(facebook\.com|fb\.com|fb\.me)$", "facebook"),
    (r"(^|\.)instagram\.com$", "instagram"),
    (r"(^|\.)tiktok\.com$", "tiktok"),
    (r"(^|\.)(t\.co|twitter\.com|x\.com)$", "x"),
    (r"(^|\.)(linkedin\.com|lnkd\.in)$", "linkedin"),
    (r"(^|\.)(bing\.com)$", "bing"),
    (r"(^|\.)(duckduckgo\.com)$", "duckduckgo"),
    (r"(^|\.)(yahoo\.com)$", "yahoo"),
    (r"(^|\.)(youtube\.com|youtu\.be)$", "youtube"),
    (r"(^|\.)(whatsapp\.com|wa\.me)$", "whatsapp"),
    (r"(^|\.)chatgpt\.com$|(^|\.)openai\.com$", "chatgpt"),
]

_BOT = re.compile(
    r"bot|crawl|spider|slurp|headless|lighthouse|pagespeed|preview|facebookexternalhit|"
    r"embedly|curl|wget|python|httpclient|java/|go-http|uptime|monitor|AfraViva-uptime",
    re.I,
)


def clean(value, max_length):
    """Lowercase, keep only safe label characters, trim to max_length."""
    value = re.sub(r"[^a-z0-9._ -]+", "", str(value or "").strip().lower())
    return re.sub(r"\s+", "-", value)[:max_length]


def source_label(raw):
    """'www.google.co.ke' -> 'google'; 'some-blog.com' -> 'some-blog.com'."""
    raw = clean(raw, 100)
    if not raw:
        return "direct"
    host = raw[4:] if raw.startswith("www.") else raw
    for pattern, label in _KNOWN:
        if re.search(pattern, host):
            return label
    return SITES.get(host, host)[:60]


def site_from_origin(origin, debug=False):
    host = (urlsplit(origin or "").hostname or "").lower()
    if host in SITES:
        return SITES[host]
    if debug and host in DEV_HOSTS:
        return "localhost"
    return None


def is_bot(user_agent):
    return not user_agent or bool(_BOT.search(user_agent))


def device(user_agent):
    return "mobile" if re.search(r"Mobi|Android|iPhone|iPad", user_agent or "") else "desktop"


def clean_path(path):
    path = str(path or "/").split("?")[0].split("#")[0]
    return (path if path.startswith("/") else "/" + path)[:200]
