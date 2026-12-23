#!/usr/bin/env python3
"""Builds the profile from the live App Store list. Standard library only.

New apps appear by themselves: the workflow runs this every day.
The banner, assets/hero.png, is a fixed picture and is not rebuilt.

  python3 tools/build.py             read the App Store, refresh every icon
  python3 tools/build.py --offline   use assets/apps.json and the saved icons
"""
import base64, json, pathlib, re, sys, urllib.request
from xml.sax.saxutils import escape

DEVELOPER = "6826886985"
VISIBLE_TILES = 9  # the rest fold into "More apps"

ROOT = pathlib.Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
SANS = "-apple-system,BlinkMacSystemFont,'SF Pro Display','Segoe UI',Helvetica,Arial,sans-serif"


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
    for old in (ASSETS / "tiles").glob("*.svg"):
        old.unlink()
    for a in apps:
        (ASSETS / "tiles" / f"{a['id']}.svg").write_text(tile(a))
    small = [link(a, f"assets/tiles/{a['id']}.svg", "32.8%") for a in apps]
    lines = ["<p>", *small[:VISIBLE_TILES], "</p>"]
    if small[VISIBLE_TILES:]:
        lines += [f"<details><summary><b>{len(small) - VISIBLE_TILES} more apps</b></summary><br>", "<p>",
                  *small[VISIBLE_TILES:], "</p>", "</details>"]
    readme = ROOT / "README.md"
    text, hits = re.subn(r"(<!-- apps -->\n).*?(<!-- /apps -->)",
                         lambda m: m[1] + "\n".join(lines) + "\n" + m[2], readme.read_text(), flags=re.S)
    if hits != 1:
        sys.exit("README.md needs one <!-- apps --> block.")
    readme.write_text(text)
    print(f"{len(apps)} apps")


main()
