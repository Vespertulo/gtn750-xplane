"""Build the offline atlas or recapture a named screen on a connected trainer."""
import argparse
import html
import json
import os
from pathlib import Path
import subprocess
import sys

BASE = Path(__file__).resolve().parent
DIRECTORY = BASE.parent / "references/screens"
INDEX = DIRECTORY / "screens.json"
CAPTURES = BASE / "captures"


def capture(taps):
    for point in [(578, 69), *taps]:
        result = subprocess.check_output(
            [sys.executable, str(BASE / "trainer.py"), "tap",
             str(point[0] / 760), str(point[1] / 515)], text=True)
    return Path(result.strip()).stem


def gallery(rows):
    cards = []
    for name, row in sorted(rows.items()):
        stem = row["capture"]
        png = CAPTURES / (stem + ".png")
        xml = png.with_suffix(".xml")
        if not png.is_file() or not xml.is_file():
            raise FileNotFoundError(f"Missing capture pair for {name}")
        label = html.escape(name.replace(".", " → ").replace("-", " "))
        img = html.escape(os.path.relpath(png, DIRECTORY))
        tree = html.escape(os.path.relpath(xml, DIRECTORY))
        cards.append(f'<figure><a href="{img}"><img loading="lazy" src="{img}" alt="{label}"></a>'
                     f'<figcaption>{label} · <a href="{tree}">UI tree</a></figcaption></figure>')
    (DIRECTORY / "index.html").write_text(
        '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" '
        'content="width=device-width,initial-scale=1"><title>GTN 750 screen atlas</title>'
        '<style>body{background:#161a20;color:#eee;font:16px system-ui;margin:20px}'
        'main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(320px,100%),1fr));gap:18px}'
        'figure{margin:0}img{width:100%;height:auto}a{color:#93d7ff}</style>'
        f'<h1>GTN 750 screen atlas</h1><p>{len(cards)} reference screens · Garmin iPad trainer 6.73.1</p>'
        '<label>Find a screen <input type="search" id="find"></label>'
        '<main>' + ''.join(cards) + '</main>'
        '<script>document.getElementById("find").oninput = event => {'
        'const query = event.target.value.trim().toLowerCase();'
        'for (const card of document.querySelectorAll("figure")) '
        'card.hidden = !card.textContent.toLowerCase().includes(query);'
        '};</script></html>')


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--recapture", help="named screen with a recorded path from Home")
    args = parser.parse_args()
    rows = json.loads(INDEX.read_text())
    if args.recapture:
        if args.recapture not in rows or not rows[args.recapture].get("fromHome"):
            parser.error("Choose a captured screen with a Home path in screens.json")
        path = rows[args.recapture]["fromHome"]
        taps = [tuple(map(int, pair.split(","))) for pair in path.split("/")]
        rows[args.recapture]["capture"] = capture(taps)
        INDEX.write_text(json.dumps(rows, indent=2) + "\n")
    gallery(rows)
