"""Writes index.html (the gallery), models.json, llms.txt and sitemap.xml from README.md.

    python3 scripts/build_pages.py
"""
import html
import json
import os
import re
import subprocess

BASE = "https://mvb78.github.io/3dcity-assets/"
LICENSE = "https://creativecommons.org/licenses/by/4.0/"
CC0 = "https://creativecommons.org/publicdomain/zero/1.0/"   # the pedal boats
AUTHOR = "Michael van Bonn"
CREDIT = "Michael van Bonn, 3dcity.live, CC BY 4.0"

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
md = open(os.path.join(ROOT, "README.md"), encoding="utf-8").read()
body = md[md.index("## Busse"):md.index("## Selbst erzeugen")]

# whole trains are assembled in the viewer from their cars: [file, position along x, turned around]
TRAINS = {"emu": ("emu", 27.0), "deck": ("deck", 27.0), "tram": ("tram", 10.32)}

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
        item = {"id": key, "category": title, "name": name, "image": image, "text": text}
        if files:
            item["slim"], item["fine"] = files[0], files[-1]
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
    both = single and item["slim"] != item["fine"]
    links = (f'<a href="{item["slim"]}" download>Schlank (.glb)</a><a href="{item["fine"]}" download>Fein (.glb)</a>'
             if both else f'<a href="{item["slim"]}" download>Modell (.glb)</a>' if single else "<span>Aus Endwagen und Mittelwagen zusammengesetzt</span>")
    e = html.escape
    return (f'<article id="{item["id"]}"><button class="shot" data-i="{index}" aria-label="{e(item["name"])} in 3D ansehen">'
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
models = []
for item in flat:
    files = {field: [BASE + f for f in ([item[field]] if isinstance(item[field], str) else dict.fromkeys(item[field]))]
             for field in ("slim", "fine")}
    models.append({"id": item["id"], "name": item["name"], "category": item["category"], "description": item["text"],
                   "page": f"{BASE}#{item['id']}", "image": BASE + item["image"], "glb": files["slim"], "glb_fine": files["fine"],
                   "license": CC0 if item["id"].endswith("-boat") else LICENSE})

person = {"@type": "Person", "name": AUTHOR, "url": "https://3dcity.live"}
graph = {"@context": "https://schema.org", "@type": "CollectionPage", "@id": BASE, "url": BASE, "inLanguage": "de",
         "name": "Freie 3D-Modelle (glTF) · 3dcity.live", "license": LICENSE, "author": person,
         "isPartOf": {"@type": "WebSite", "name": "3DCITY.LIVE", "url": "https://3dcity.live"},
         "mainEntity": {"@type": "ItemList", "numberOfItems": len(models), "itemListElement": [
             {"@type": "ListItem", "position": i + 1, "item": {
                 "@type": "3DModel", "@id": m["page"], "url": m["page"], "name": m["name"], "description": m["description"],
                 "genre": m["category"], "image": m["image"], "license": m["license"], "creator": person, "creditText": CREDIT,
                 "isAccessibleForFree": True,
                 "encoding": [{"@type": "MediaObject", "contentUrl": u, "encodingFormat": "model/gltf-binary"}
                              for u in dict.fromkeys(m["glb"] + m["glb_fine"])]}}
             for i, m in enumerate(models)]}}


def write(name, text):
    with open(os.path.join(ROOT, name), "w", encoding="utf-8") as f:
        f.write(text)


write("models.json", json.dumps({"title": "Freie 3D-Modelle von 3dcity.live", "license": LICENSE, "attribution": CREDIT,
                                 "website": "https://3dcity.live", "format": "glTF 2.0 binary (.glb)",
                                 "units": "metres, Y up; vehicles and trains face +X, playground equipment and fountains face +Z",
                                 "models": models}, ensure_ascii=False, indent=1) + "\n")

llms = [f"# Freie 3D-Modelle von 3dcity.live (free 3D models)", "",
        f"> Self-built glTF (.glb) models of buses, cars, vans, trucks, trains, trams, playground equipment, fountains and Cologne Cathedral by {AUTHOR}. "
        "Free to use, also commercially, under CC BY 4.0, the pedal boats under CC0 1.0 (generator scripts: MIT). Used in the 3D city worlds of https://3dcity.live.", "",
        f"Attribution: \"3D models by {AUTHOR}, 3dcity.live (https://3dcity.live), CC BY 4.0\"", "",
        "Format: binary glTF 2.0, metres, Y up. Vehicles and trains face +X, playground equipment and fountains face +Z. No textures, no UVs; "
        "recolour by material name (for example `paint`). Most models have a slim and a fine (`-max`) file, the Cologne landmarks have one.", "",
        "## Catalogue", "", f"- [models.json]({BASE}models.json): machine-readable list with all file URLs",
        f"- [Gallery]({BASE}): pictures and 3D viewer (German)",
        "- [Source and scripts](https://github.com/mvb78/3dcity-assets)", ""]
for sec in sections:
    llms += [f"## {sec['title']}", ""]
    for m in (m for m in models if m["category"] == sec["title"]):
        links = ", ".join(f"[{u.rsplit('/', 1)[1]}]({u})" for u in dict.fromkeys(m["glb"] + m["glb_fine"]))
        llms.append(f"- {m['name']}: {m['text'] if 'text' in m else m['description']} Files: {links}")
    llms.append("")
write("llms.txt", "\n".join(llms))

day = subprocess.run(["date", "+%F"], capture_output=True, text=True).stdout.strip()
images = "".join(f"<image:image><image:loc>{m['image']}</image:loc></image:image>" for m in models)
write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
      f'xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">\n<url><loc>{BASE}</loc><lastmod>{day}</lastmod>{images}</url>\n</urlset>\n')

ld = json.dumps(graph, ensure_ascii=False).replace("</", "<\\/")
page = page.replace("%JSONLD%", ld).replace("%BASE%", BASE).replace("%NAV%", nav).replace("%MAIN%", "\n".join(main)).replace("%DATA%", json.dumps(flat, ensure_ascii=False))
open(os.path.join(ROOT, "index.html"), "w", encoding="utf-8").write(page)
print("index.html:", len(flat), "models")
