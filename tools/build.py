#!/usr/bin/env python3
"""Builds the profile from the live App Store list. Standard library only.

New apps appear by themselves: the workflow runs this every day.
To change the three big cards, edit FEATURED and add assets/shots/<id>.jpg (620 px wide).

  python3 tools/build.py             read the App Store, refresh every icon
  python3 tools/build.py --offline   use assets/apps.json and the saved icons
"""
import base64, json, pathlib, re, sys, urllib.request
from xml.sax.saxutils import escape

DEVELOPER = "6826886985"
FEATURED = ["6829249658", "6840986383", "6836490162"]  # Pip, Wide Awake, Imsak
VISIBLE_TILES = 9  # the rest fold into "More apps"

ROOT = pathlib.Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
SANS = "-apple-system,BlinkMacSystemFont,'SF Pro Display','Segoe UI',Helvetica,Arial,sans-serif"
MONO = "ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,monospace"


def get(url):
    with urllib.request.urlopen(url, timeout=30) as response:
        return response.read()


def load_apps(offline):
    saved = ASSETS / "apps.json"
    if offline:
        return json.loads(saved.read_text())
    url = f"https://itunes.apple.com/lookup?id={DEVELOPER}&entity=software&limit=200&country=us"
    found = [r for r in json.loads(get(url))["results"] if r.get("kind") == "software"]
    before = json.loads(saved.read_text()) if saved.exists() else []
    # A short or empty answer is more likely a bad response than several apps removed at once.
    if not found or len(found) < len(before) - 1:
        sys.exit(f"App Store returned {len(found)} apps, expected about {len(before)}. Nothing changed.")
    apps = []
    for r in found:
        name, _, about = r["trackName"].partition(":")
        apps.append({"id": str(r["trackId"]), "name": name.strip(),
                     "about": about.strip() or r["primaryGenreName"], "released": r["releaseDate"][:10]})
        icon = get(r["artworkUrl100"].replace("100x100bb", "160x160bb"))
        (ASSETS / "icons" / f"{r['trackId']}.jpg").write_bytes(icon)
    apps.sort(key=lambda a: (a["released"], a["id"]), reverse=True)
    saved.write_text(json.dumps(apps, indent=2, ensure_ascii=False) + "\n")
    return apps


def data(path):
    return "data:image/jpeg;base64," + base64.b64encode(path.read_bytes()).decode()


def icon(app):
    return data(ASSETS / "icons" / f"{app['id']}.jpg")


def fit(text, limit):
    return text if len(text) <= limit else text[:limit - 1].rstrip() + "…"


def hero(apps):
    """Name on the left, a drifting wall of every icon on the right."""
    size, step, columns = 112, 136, 5
    defs = "".join(
        f'<g id="i{n}"><image width="{size}" height="{size}" clip-path="url(#r)" href="{icon(a)}"/>'
        f'<rect x=".5" y=".5" width="{size-1}" height="{size-1}" rx="25.5" fill="none" stroke="#fff" stroke-opacity=".16"/></g>'
        for n, a in enumerate(apps))
    wall = ""
    for c in range(columns):
        # Each column starts elsewhere in the list, and shows at least 7 so the loop has no gap.
        count = max(7, min(len(apps), 12))
        picks = [(c * 3 + n) % len(apps) for n in range(count)]
        uses = "".join(f'<use href="#i{p}" y="{n*step}"/>' for n, p in enumerate(picks + picks))
        way = "up" if c % 2 == 0 else "down"
        wall += (f'<g transform="translate({c*step} 0)"><g class="{way}" style="--d:-{count*step}px;'
                 f'animation-duration:{count*(6+c%3)}s">{uses}</g></g>')
    n = len(apps)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 460" width="1200" height="460" role="img" aria-label="Zain Najam Khan, iOS engineer. {n} apps live on the App Store.">
<style>.up,.down{{animation:up linear infinite}}.down{{animation-name:down}}@keyframes up{{to{{transform:translateY(var(--d))}}}}@keyframes down{{from{{transform:translateY(var(--d))}}to{{transform:none}}}}@media (prefers-reduced-motion:reduce){{.up,.down{{animation:none}}}}</style>
<defs><clipPath id="card"><rect width="1200" height="460" rx="28"/></clipPath><clipPath id="r"><rect width="{size}" height="{size}" rx="26"/></clipPath>
<linearGradient id="fade" x1="0" x2="1"><stop offset=".5" stop-color="#07080c"/><stop offset=".7" stop-color="#07080c" stop-opacity=".25"/><stop offset="1" stop-color="#07080c" stop-opacity="0"/></linearGradient>
<linearGradient id="edge" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#07080c" stop-opacity=".75"/><stop offset=".25" stop-color="#07080c" stop-opacity="0"/><stop offset=".75" stop-color="#07080c" stop-opacity="0"/><stop offset="1" stop-color="#07080c" stop-opacity=".75"/></linearGradient>
<radialGradient id="glow" cx=".82" cy=".5" r=".55"><stop offset="0" stop-color="#2f6fe4" stop-opacity=".55"/><stop offset="1" stop-color="#2f6fe4" stop-opacity="0"/></radialGradient>{defs}</defs>
<g clip-path="url(#card)"><rect width="1200" height="460" fill="#07080c"/><rect width="1200" height="460" fill="url(#glow)"/>
<g transform="translate(680 -170) rotate(12 340 400)">{wall}</g>
<rect width="1200" height="460" fill="url(#fade)"/><rect width="1200" height="460" fill="url(#edge)"/>
<circle cx="78" cy="112" r="5" fill="#34d27b"/><text x="96" y="118" font-family="{MONO}" font-size="17" fill="#b8c2d0">{n} apps live on the App Store</text>
<g font-family="{SANS}"><text x="68" y="214" font-size="84" font-weight="800" letter-spacing="-3" fill="#fff">Zain Najam</text><text x="68" y="296" font-size="84" font-weight="800" letter-spacing="-3" fill="#fff">Khan</text>
<text x="72" y="354" font-size="25" fill="#dfe6f1">iOS engineer. I design, build and ship my own apps.</text><text x="72" y="388" font-size="20" fill="#8b95a5">Previously Bayut, dubizzle and OLX</text></g></g>
<rect x=".5" y=".5" width="1199" height="459" rx="27.5" fill="none" stroke="#fff" stroke-opacity=".12"/></svg>
'''


def featured(app):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 620 1040" width="620" height="1040">
<defs><clipPath id="c"><rect width="620" height="1040" rx="44"/></clipPath><clipPath id="s"><rect width="620" height="892"/></clipPath><clipPath id="r"><rect x="32" y="916" width="100" height="100" rx="23"/></clipPath></defs>
<g clip-path="url(#c)"><rect width="620" height="1040" fill="#0f1218"/><image width="620" height="1348" preserveAspectRatio="xMidYMin slice" clip-path="url(#s)" href="{data(ASSETS / "shots" / (app["id"] + ".jpg"))}"/>
<image x="32" y="916" width="100" height="100" clip-path="url(#r)" href="{icon(app)}"/>
<g font-family="{SANS}"><text x="156" y="960" font-size="42" font-weight="700" fill="#fff">{escape(fit(app["name"], 18))}</text><text x="156" y="1000" font-size="28" fill="#9aa4b2">{escape(fit(app["about"], 30))}</text></g></g>
<rect x="1" y="1" width="618" height="1038" rx="43" fill="none" stroke="#fff" stroke-opacity=".16" stroke-width="2"/></svg>
'''


def tile(app):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 92" width="320" height="92">
<defs><clipPath id="r"><rect x="16" y="16" width="60" height="60" rx="14"/></clipPath></defs>
<rect x=".5" y=".5" width="319" height="91" rx="19.5" fill="#0f1218" stroke="#30363d"/><image x="16" y="16" width="60" height="60" clip-path="url(#r)" href="{icon(app)}"/>
<g font-family="{SANS}"><text x="92" y="43" font-size="21" font-weight="700" fill="#fff">{escape(fit(app["name"], 18))}</text><text x="92" y="66" font-size="15" fill="#9aa4b2">{escape(fit(app["about"], 28))}</text></g></svg>
'''


def link(app, path, width):
    alt = escape(f'{app["name"]}: {app["about"]}', {'"': "&quot;"})
    return f'<a href="https://apps.apple.com/app/id{app["id"]}"><img src="{path}" width="{width}" alt="{alt}"></a>'


def main():
    apps = load_apps("--offline" in sys.argv)
    by_id = {a["id"]: a for a in apps}
    big = [by_id[i] for i in FEATURED if i in by_id and (ASSETS / "shots" / f"{i}.jpg").exists()]
    rest = [a for a in apps if a not in big]
    for old in (ASSETS / "tiles").glob("*.svg"):
        old.unlink()
    (ASSETS / "hero.svg").write_text(hero(apps))
    for a in big:
        (ASSETS / "tiles" / f"featured-{a['id']}.svg").write_text(featured(a))
    for a in rest:
        (ASSETS / "tiles" / f"{a['id']}.svg").write_text(tile(a))
    small = [link(a, f"assets/tiles/{a['id']}.svg", "32.8%") for a in rest]
    lines = ["<p>", *[link(a, f"assets/tiles/featured-{a['id']}.svg", "32.8%") for a in big], "</p>",
             "<p>", *small[:VISIBLE_TILES], "</p>"]
    if small[VISIBLE_TILES:]:
        lines += [f"<details><summary><b>{len(small) - VISIBLE_TILES} more apps</b></summary><br>", "<p>",
                  *small[VISIBLE_TILES:], "</p>", "</details>"]
    readme = ROOT / "README.md"
    text, hits = re.subn(r"(<!-- apps -->\n).*?(<!-- /apps -->)",
                         lambda m: m[1] + "\n".join(lines) + "\n" + m[2], readme.read_text(), flags=re.S)
    if hits != 1:
        sys.exit("README.md needs one <!-- apps --> block.")
    readme.write_text(text)
    print(f"{len(apps)} apps, {len(big)} featured")


main()
