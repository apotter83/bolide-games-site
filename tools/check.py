#!/usr/bin/env python3
"""Structural rules for the site. Run from the repo root: python3 tools/check.py"""
import re, sys, os
from html.parser import HTMLParser

# What a correctly trimmed mark looks like, as the ASPECT of its viewBox. Exact viewBox
# numbers are NOT checked: each delivery from the designer uses different artboards
# (delivery 1 was 1000x1000 throughout, delivery 2 used 1000x440 plus tight icon boxes),
# so the crop numbers legitimately change while the artwork does not. What must hold is
# that the mark fills its box — an untrimmed file shows up as a wrong aspect.
EXPECT_ASPECT = {
    "bolide-on-light.svg": 3.05, "bolide-on-dark.svg": 3.05,
    "bolide-black.svg": 3.05, "bolide-white.svg": 3.05,
    "meteor-black.svg": 1.61, "meteor-red.svg": 1.61,
    "app-icon-black.svg": 1.00, "app-icon-red.svg": 1.00,
}
ASPECT_TOL = 0.06        # 6%: covers antialiasing and a designer's minor redraw, not an untrimmed box

errors = []
OWN_LINKS = ("https://www.youtube.com/@bolidegames", "https://www.youtube.com/watch?v=6ovTwBm0Qi8",
             "https://youtu.be/cp50UBKdyt4", "https://youtu.be/j8hbIUd0aLE",
             "https://play.google.com/store/apps/details?id=games.bolide.clancrossing")

class P(HTMLParser):
    def __init__(s): super().__init__(); s.ids=set(); s.title=False; s.lang=None; s.links=[]
    def handle_starttag(s, tag, attrs):
        a = dict(attrs)
        if tag == "html": s.lang = a.get("lang")
        if tag == "title": s.title = True
        if "id" in a: s.ids.add(a["id"])
        if tag == "img":
            for k in ("alt", "width", "height"):
                if k not in a: errors.append(f"{s.f}: <img src={a.get('src')}> missing {k}")
        for k in ("src", "href"):
            v = a.get(k)
            # nothing is ever LOADED from a third party (the privacy page promises it); plain
            # <a> links out are allowed only to the places we own, listed here
            if v and re.match(r"https?://", v) and not (tag == "a" and k == "href" and v.startswith(OWN_LINKS)):
                errors.append(f"{s.f}: external {k}={v}")
            if v: s.links.append(v)

def page(f):
    p = P(); p.f = f; p.feed(open(f).read())
    if p.lang != "en": errors.append(f"{f}: html lang != en")
    if not p.title: errors.append(f"{f}: no <title>")
    return p

for name, want in EXPECT_ASPECT.items():
    path = os.path.join("img", name)
    if not os.path.exists(path): errors.append(f"missing {path}"); continue
    txt = open(path).read()
    m = re.search(r'viewBox="\s*([-\d.]+)[ ,]+([-\d.]+)[ ,]+([-\d.]+)[ ,]+([-\d.]+)', txt)
    if not m: errors.append(f"{path}: no viewBox"); continue
    vw, vh = float(m.group(3)), float(m.group(4))
    if vh <= 0: errors.append(f"{path}: zero-height viewBox"); continue
    got = vw / vh
    if abs(got - want) / want > ASPECT_TOL:
        errors.append(f"{path}: aspect {got:.3f} != {want:.2f} (+/-{ASPECT_TOL:.0%}) — is it trimmed?")
    for r in re.findall(r'<rect\b[^>]*/>', txt):
        rw = re.search(r'width="([\d.]+)', r); rh = re.search(r'height="([\d.]+)', r)
        if rw and rh and float(rw.group(1)) >= vw * 0.99 and float(rh.group(1)) >= vh * 0.99:
            errors.append(f"{path}: full-artboard rect still present (the ground, not the mark)")

for f in ("img/favicon.svg", "img/apple-touch-icon.png", "img/og.png", "img/dodgeball-vr-logo.webp",
          "img/dodgeball-vr-vs-1600.webp", "img/dodgeball-vr-vs-800.webp",
          "img/dodgeball-vr-trailer-poster.webp", "video/dodgeball-vr-trailer-v21.mp4"):
    if not os.path.exists(f): errors.append(f"missing {f}")

# Cloudflare Pages refuses any single file over 25 MiB (the raw 1080p60 trailer was 30 MB).
for d, _, fs in os.walk("."):
    if ".git" in d: continue
    for n in fs:
        p = os.path.join(d, n)
        if os.path.getsize(p) > 25 * 1024 * 1024: errors.append(f"{p}: {os.path.getsize(p)/2**20:.1f} MiB, over Pages' 25 MiB file limit")

# Every page: the shared menu, the footer's privacy link, a way back home, and every local
# link or asset pointing at a file that exists (Pages serves foo.html as /foo).
PAGES = sorted(f for f in os.listdir(".") if f.endswith(".html"))
for f in ("index.html", "privacy.html", "clan-crossing.html", "dodgeball-vr.html", "press.html", "404.html"):
    if f not in PAGES: errors.append(f"missing {f}")

# Browsers keep style.css for hours (the zone's browser cache TTL), so a changed stylesheet
# needs a new ?v= on every page at once, or phones show new pages with the old styles.
STYLE = re.search(r'href="(/style\.css[^"]*)"', open("index.html").read()).group(1) if os.path.exists("index.html") else ""

def local_file(link):
    path = link.split("#")[0].split("?")[0].lstrip("/")
    if path == "": return "index.html"
    if os.path.splitext(path)[1]: return path
    return path.rstrip("/") + ".html"

for f in PAGES:
    pg = page(f)
    for need in ("/", "/clan-crossing", "/dodgeball-vr", "/press", "/privacy", "mailto:support@bolide.games"):
        if need not in pg.links: errors.append(f"{f}: no link to {need}")
    for v in pg.links:
        if v.startswith("/") and not v.startswith("//") and not os.path.exists(local_file(v)):
            errors.append(f"{f}: {v} points at nothing ({local_file(v)} missing)")
    txt = open(f).read()
    css = re.findall(r'href="(/style\.css[^"]*)"', txt)
    if css != [STYLE]: errors.append(f"{f}: stylesheet {css} != {STYLE} (bump ?v= on every page together)")
    if re.search(r"<script|fonts\.googleapis|fonts\.gstatic", txt): errors.append(f"{f}: script or Google Fonts reference")
    for bad in ("discord", "twitter"):  # nothing may point at what does not exist
        if re.search(bad, txt, re.I): errors.append(f"{f}: mentions '{bad}'")
    # ponytail: an Apple badge appears only once the app is live; flip this when it is
    if re.search(r"app-store-badge|apps\.apple\.com", txt): errors.append(f"{f}: App Store badge/link before the app is live")
if os.path.exists("index.html"):
    idx = page("index.html")
    for i in ("games", "about"):
        if i not in idx.ids: errors.append(f"index.html: no id={i}")
if os.path.exists("style.css") and re.search(r"fonts\.googleapis|fonts\.gstatic", open("style.css").read()):
    errors.append("style.css: Google Fonts reference")

print("\n".join(errors) if errors else "check: ok"); sys.exit(1 if errors else 0)
