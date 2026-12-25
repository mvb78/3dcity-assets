"""Writes index.html (the gallery) from README.md.

    python3 scripts/build_pages.py
"""
import html
import json
import os
import re

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
md = open(os.path.join(ROOT, "README.md"), encoding="utf-8").read()
body = md[md.index("## Busse"):md.index("## Selbst erzeugen")]

# whole trains are assembled in the viewer from their cars: [file, position along x, turned around]
TRAINS = {"emu": ("emu", 27.0), "tram": ("tram", 10.32)}

sections = []
for block in re.split(r"^## ", body, flags=re.M)[1:]:
    title, rest = block.split("\n", 1)
    items = []
    for part in re.split(r"^### ", rest, flags=re.M)[1:]:
        name = part.split("\n", 1)[0]
        image = re.search(r"\]\((img/[\w-]+\.jpg)\)", part).group(1)
        key = os.path.splitext(os.path.basename(image))[0]
        text = next(line for line in part.split("\n")[1:] if line and not line.startswith(("!", "[")))
        files = re.findall(r"\]\((models/[\w/-]+\.glb)\)", part)
        item = {"name": name, "image": image, "text": text}
        if files:
            item["slim"], item["fine"] = files
            item["parts"] = [[0, 0, False]]
        else:
            prefix, step = TRAINS[key]
            for field, suffix in (("slim", ""), ("fine", "-max")):
                item[field] = [f"models/trains/{prefix}-{car}{suffix}.glb" for car in ("cab", "mid", "cab")]
            item["parts"] = [[0, step, False], [1, 0, False], [2, -step, True]]
        items.append(item)
    sections.append({"title": title, "items": items})


def card(item, index):
    single = isinstance(item["slim"], str)
    links = (f'<a href="{item["slim"]}" download>Schlank (.glb)</a><a href="{item["fine"]}" download>Fein (.glb)</a>'
             if single else "<span>Aus Endwagen und Mittelwagen zusammengesetzt</span>")
    e = html.escape
    return (f'<article><button class="shot" data-i="{index}" aria-label="{e(item["name"])} in 3D ansehen">'
            f'<img src="{item["image"]}" alt="{e(item["name"])}" width="960" height="540" loading="lazy">'
            f'<span class="tag">In 3D ansehen</span></button>'
            f'<div class="info"><h3>{e(item["name"])}</h3><p>{e(item["text"])}</p><div class="links">{links}</div></div></article>')


flat, main = [], []
for n, sec in enumerate(sections):
    cards = []
    for item in sec["items"]:
        cards.append(card(item, len(flat)))
        flat.append(item)
    main.append(f'<section id="s{n}"><h2>{html.escape(sec["title"])}</h2><div class="grid">{"".join(cards)}</div></section>')
nav = "".join(f'<a href="#s{n}">{html.escape(s["title"])}</a>' for n, s in enumerate(sections))

page = open(os.path.join(ROOT, "scripts", "page.html"), encoding="utf-8").read()
page = page.replace("%NAV%", nav).replace("%MAIN%", "\n".join(main)).replace("%DATA%", json.dumps(flat, ensure_ascii=False))
open(os.path.join(ROOT, "index.html"), "w", encoding="utf-8").write(page)
print("index.html:", len(flat), "models")
