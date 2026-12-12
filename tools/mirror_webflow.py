#!/usr/bin/env python3
"""Mirror the Katona Motors Webflow site into ./public as a static site.

Usage:  python3 -I tools/mirror_webflow.py [--src https://katonamotors.webflow.io] [--out public]

What it does
- downloads the pages listed in PAGES (+ 404) and saves them as <slug>.html
  (Cloudflare Pages serves /rolunk from rolunk.html, so URLs stay the same)
- downloads every asset from the Webflow CDNs referenced in HTML / CSS
  (src, href, srcset, data-src, CSS url()) into public/assets/ and rewrites the links
- removes SRI integrity attributes (rewritten CSS would no longer match)
- removes data-wf-domain (webflow.js shows the Webflow badge when it points to *.webflow.io
  on another host); keeps data-wf-page / data-wf-site and webflow.js (interactions need them)
- replaces the Google Fonts WebFont loader with self-hosted fonts (assets/fonts/fonts.css)
- replaces the Flowappz cookie script and the unconditional gtag snippet with
  assets/js/cookie-consent.js (GA only after consent)
- fixes the home page mailto (info@katonamotors.com -> .hu); sets lang="hu"; fixes the template title/description/og:image left on the 404 page
"""
import argparse
import os
import re
import sys
import urllib.parse
import urllib.request

SITE_ID = "6849d6f3ded786e34bc4b3bf"
PAGES = {"": "index.html", "rolunk": "rolunk.html", "szolgaltatasok": "szolgaltatasok.html",
         "kapcsolat": "kapcsolat.html", "404": "404.html"}
CDN_RE = re.compile(r"https://(?:cdn\.prod\.website-files\.com|assets-global\.website-files\.com|"
                    r"uploads-ssl\.webflow\.com|d3e54v103j8qbb\.cloudfront\.net)/[^\"'\s)>,]+")
UA = {"User-Agent": "Mozilla/5.0 (static-mirror)"}


def fetch(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def local_path(url):
    """CDN URL -> (path relative to out dir on disk, URL path used in HTML/CSS)."""
    u = urllib.parse.urlsplit(url)
    parts = u.path.lstrip("/").split("/")
    if u.netloc == "d3e54v103j8qbb.cloudfront.net":
        parts = ["webflow"] + parts
    elif parts[0] == SITE_ID:
        parts = parts[1:]
    web = "/assets/" + "/".join(parts)                       # keeps %-encoding for the browser
    disk = "assets/" + "/".join(urllib.parse.unquote(p) for p in parts)
    return disk, web


class Mirror:
    def __init__(self, out):
        self.out = out
        self.done = {}

    def asset(self, url):
        url = url.replace("&amp;", "&")
        if url in self.done:
            return self.done[url]
        disk, web = local_path(url.split("?")[0])
        self.done[url] = web
        dest = os.path.join(self.out, disk)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        try:
            data = fetch(url)
        except Exception as e:  # noqa: BLE001
            print(f"  ! {url}: {e}", file=sys.stderr)
            self.done[url] = url  # keep remote link
            return url
        if dest.endswith(".css"):
            data = self.rewrite(data.decode("utf-8")).encode("utf-8")
        with open(dest, "wb") as f:
            f.write(data)
        print(f"  + {disk}")
        return web

    def rewrite(self, text):
        return CDN_RE.sub(lambda m: self.asset(m.group(0)), text)


def fix_404(html):
    """The 404 page still carries the Autocar X template's title/description."""
    t = "Az oldal nem található - Katona Motors"
    html = re.sub(r"<title>[^<]*</title>", f"<title>{t}</title>", html, count=1)
    html = re.sub(r'<meta content="[^"]*" (name="description"|property="og:description"|name="twitter:description"|'
                  r'property="og:image"|name="twitter:image")/>',
                  "", html)
    html = re.sub(r'<meta content="[^"]*" (property="og:title"|name="twitter:title")/>',
                  rf'<meta content="{t}" \1/>', html)
    return html.replace("<head>", '<head><meta name="robots" content="noindex"/>', 1)


def clean_html(html):
    html = re.sub(r'\s+data-wf-domain="[^"]*"', "", html, count=1)
    html = re.sub(r'(<html[^>]*?)\slang="[^"]*"', r'\1 lang="hu"', html, count=1)
    html = re.sub(r'\s+integrity="[^"]*"', "", html)
    html = re.sub(r'(<(?:script|link)[^>]*?)\s+crossorigin="anonymous"', r"\1", html)
    # Google Fonts loader -> self-hosted fonts
    html = re.sub(r'<link href="https://fonts\.googleapis\.com" rel="preconnect"/>', "", html)
    html = re.sub(r'<link href="https://fonts\.gstatic\.com" rel="preconnect"/>', "", html)
    html = re.sub(r'<script src="https://ajax\.googleapis\.com/ajax/libs/webfont/[^"]+"[^>]*></script>'
                  r'<script type="text/javascript">WebFont\.load\(.*?\);</script>',
                  '<link href="/assets/fonts/fonts.css" rel="stylesheet" type="text/css"/>', html,
                  flags=re.S)
    html = html.replace('<link href="https://cdn.prod.website-files.com" rel="preconnect"/>', "")
    # Cookie consent: GA is loaded by assets/js/cookie-consent.js only after consent,
    # so drop Webflow's unconditional gtag snippet and the Flowappz script.
    html = re.sub(r'<!-- Google tag \(gtag\.js\) -->\s*<script async src="https://www\.googletagmanager\.com/gtag/js\?id=[^"]+"></script>\s*'
                  r'<script>.*?gtag\(\'config\'[^<]*</script>', "", html, count=1, flags=re.S)
    html = re.sub(r'<script src="https://cookie-consent-cdn-prod\.pages\.dev/[^"]+"[^>]*></script>',
                  '<script src="/assets/js/cookie-consent.js" type="text/javascript"></script>', html)
    # the home page in Webflow links to the wrong address (.com instead of .hu)
    html = html.replace("mailto:info@katonamotors.com", "mailto:info@katonamotors.hu")
    return html


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default="https://katonamotors.webflow.io")
    ap.add_argument("--out", default="public")
    a = ap.parse_args()
    m = Mirror(a.out)
    os.makedirs(a.out, exist_ok=True)
    for slug, fname in PAGES.items():
        print(f"page /{slug} -> {fname}")
        html = fetch(f"{a.src}/{slug}").decode("utf-8")
        if "ajax.googleapis.com/ajax/libs/webfont" in html and "WebFont.load" not in html:
            print("  ! unexpected font loader markup", file=sys.stderr)
        html = clean_html(m.rewrite(html))
        if fname == "404.html":
            html = fix_404(html)
        if "WebFont.load" in html:
            print("  ! WebFont loader not replaced", file=sys.stderr)
        with open(os.path.join(a.out, fname), "w", encoding="utf-8") as f:
            f.write(html)
    print(f"{len(m.done)} assets")


if __name__ == "__main__":
    main()
