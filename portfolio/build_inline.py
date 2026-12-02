#!/usr/bin/env python3
"""Build the self-contained Transfer Coach case page.

index.src.html references pictures as media/... and demo/screens/...; this script compresses every picture the
page uses into WebP, embeds each one once as a data URI and writes index.html, so every picture shows on a
poor connection.

Usage (from portfolio/):  python3 build_inline.py
"""
import base64, io, json, re, sys
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
import scale_css
from pathlib import Path
from PIL import Image

HERE = Path(__file__).resolve().parent
SRC, OUT = HERE / "index.src.html", HERE / "index.html"
PATH_RE = r"(?:media|demo/screens)/[A-Za-z0-9_\-/]+\.(?:jpg|png|webp)"


def rule(rel):
    if rel.startswith("demo/screens/"):
        return 400, 72
    name = Path(rel).name
    if name in ("banner-wide.webp",):
        return 1500, 74
    if name in ("affinity.webp", "journey.webp"):
        return 1700, 72
    if name.startswith("mf-"):
        return 400, 72
    return 1300, 74


def to_webp(path, width, quality):
    im = Image.open(path)
    im = im.convert("RGBA") if im.mode in ("RGBA", "LA", "P") else im.convert("RGB")
    if im.width > width:
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    buf = io.BytesIO(); im.save(buf, "WEBP", quality=quality, method=6)
    return buf.getvalue()


def main():
    html = SRC.read_text(encoding="utf-8")
    used = set(re.findall(PATH_RE, html))
    used |= {f"demo/screens/{p.name}" for p in (HERE / "demo" / "screens").glob("*.webp")}  # built at run time
    img_map, total = {}, 0
    for rel in sorted(used):
        w, q = rule(rel)
        b = to_webp(HERE / rel, w, q); total += len(b)
        img_map[rel] = "data:image/webp;base64," + base64.b64encode(b).decode()
    html = html.replace('src="media/', 'data-s="media/').replace('src="demo/screens/', 'data-s="demo/screens/')
    leftover = re.findall(r'(?:src|href)="(?:media|demo/screens)/', html)
    assert not leftover, leftover
    resolver = (
        "<script>window.IMG_MAP=" + json.dumps(img_map, separators=(",", ":")) + ";"
        "window.U=function(p){return IMG_MAP[p]||p};"
        "(function(){function fix(n){if(n.nodeType!==1)return;var a=[];if(n.matches&&n.matches('[data-s]'))a.push(n);"
        "if(n.querySelectorAll)a=a.concat([].slice.call(n.querySelectorAll('[data-s]')));"
        "a.forEach(function(e){if(e.dataset.s&&!e.getAttribute('src'))e.src=U(e.dataset.s)})}"
        "new MutationObserver(function(ms){ms.forEach(function(m){m.addedNodes.forEach(fix)})}).observe(document.documentElement,{childList:true,subtree:true});"
        "document.addEventListener('DOMContentLoaded',function(){fix(document.body)})})();</script>\n"
    )
    html = html.replace("<body>", "<body>\n" + resolver, 1)
    html = scale_css.apply(html)
    OUT.write_text(html, encoding="utf-8")
    print(f"{len(img_map)} images, {total/1024:.0f} KB compressed, index.html {OUT.stat().st_size/1024:.0f} KB")


if __name__ == "__main__":
    main()
