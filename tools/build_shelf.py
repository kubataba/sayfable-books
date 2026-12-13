#!/usr/bin/env python3
"""Build the shelf release: square covers plus catalog.json with shelf fields.

Inputs:
  tools/shelf.json            genre, summary, author/translator years, cover source per book
  --base <catalog.json>       the PUBLISHED catalogue the new one extends (books-v2 asset)

Outputs:
  covers/<slug>.jpg           600 x 600 (smaller only when the source is), JPEG
  catalog.json                base catalogue + shelf fields, release_tag = --tag
  <work>/sheet.jpg            every cover and candidate with its credit, for review (not published)

A cover that fails the licence check stops the build: nothing is written. The rule: the file's
licence on Wikimedia Commons is Public domain or CC0, and the artist died at least 71 years ago
(or, for an anonymous work, it was published at least 71 years ago).

Usage:
  ~/ml-env/bin/python tools/build_shelf.py --base ~/ml-work/shelf620/catalog-v2.json \
      --work ~/ml-work/shelf620 --tag books-v3
"""
import argparse
import datetime as dt
import hashlib
import io
import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

REPO = Path(__file__).resolve().parent.parent
USER_AGENT = "sayfable-books-build/1.0 (https://github.com/kubataba/sayfable-books)"
COMMONS_API = "https://commons.wikimedia.org/w/api.php"
RELEASE_URL = "https://github.com/kubataba/sayfable-books/releases/download/{tag}/{name}"
SIDE = 600
MIN_SIDE = 400
TARGET_BYTES = 60 * 1024
FREE_LICENCES = ("Public domain", "CC0")


def fetch(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()


def commons_info(files: list[str]) -> dict[str, dict]:
    """File name (as written in shelf.json) -> {url, thumb, licence, page}."""
    out: dict[str, dict] = {}
    for i in range(0, len(files), 40):
        chunk = files[i:i + 40]
        q = urllib.parse.urlencode({
            "action": "query", "format": "json", "prop": "imageinfo",
            "iiprop": "url|extmetadata|size", "iiurlwidth": 1200,
            "titles": "|".join("File:" + f for f in chunk),
        })
        data = json.loads(fetch(f"{COMMONS_API}?{q}"))
        alias = {}
        for n in data["query"].get("normalized", []):
            alias[n["to"]] = n["from"]
        for page in data["query"]["pages"].values():
            title = page["title"]
            asked = alias.get(title, title)[len("File:"):]
            info = (page.get("imageinfo") or [None])[0]
            if info is None:
                out[asked] = {"missing": True}
                continue
            meta = info.get("extmetadata", {})
            out[asked] = {
                "url": info["url"],
                "thumb": info.get("thumburl") or info["url"],
                "licence": meta.get("LicenseShortName", {}).get("value", ""),
                "page": info["descriptionurl"],
                "width": info["width"], "height": info["height"],
            }
        time.sleep(1)
    return out


def licence_problem(cover: dict, licence: str, year_now: int) -> str | None:
    if not licence.startswith(FREE_LICENCES):
        return f"licence «{licence}» is neither Public domain nor CC0"
    limit = year_now - 71
    if cover.get("artist"):
        died = cover.get("artist_died")
        if died is None:
            return "artist named but artist_died missing"
        if died > limit:
            return f"artist died {died}, after {limit}"
    else:
        published = cover.get("published")
        if published is None:
            return "anonymous work without a publication year"
        if published > limit:
            return f"anonymous work published {published}, after {limit}"
    return None


def square(img: Image.Image, crop: dict | None) -> Image.Image:
    crop = crop or {}
    w, h = img.size
    side = int(min(w, h) * crop.get("size", 1.0))
    cx = crop.get("cx", 0.5) * w
    cy = crop.get("cy", 0.5) * h
    left = int(min(max(cx - side / 2, 0), w - side))
    top = int(min(max(cy - side / 2, 0), h - side))
    box = img.crop((left, top, left + side, top + side))
    if side > SIDE:
        box = box.resize((SIDE, SIDE), Image.LANCZOS)
    return box


def as_rgb(raw: bytes) -> Image.Image:
    img = Image.open(io.BytesIO(raw))
    img.load()
    if img.mode in ("RGBA", "LA", "P"):
        img = img.convert("RGBA")
        bg = Image.new("RGBA", img.size, (255, 255, 255, 255))
        bg.alpha_composite(img)
        img = bg
    return img.convert("RGB")


def jpeg(img: Image.Image) -> bytes:
    """Highest quality from 80 down to 60 that fits TARGET_BYTES; line engravings need the lower end."""
    data = b""
    for quality in range(80, 59, -4):
        buf = io.BytesIO()
        img.save(buf, "JPEG", quality=quality, optimize=True, progressive=True)
        data = buf.getvalue()
        if len(data) <= TARGET_BYTES:
            break
    return data


def font(size: int):
    for path in ("/System/Library/Fonts/Helvetica.ttc", "/System/Library/Fonts/SFNS.ttf"):
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            pass
    return ImageFont.load_default()


def sheet(tiles: list[tuple[str, str, Image.Image]], path: Path) -> None:
    cell, cols, text_h = 240, 6, 64
    rows = (len(tiles) + cols - 1) // cols
    canvas = Image.new("RGB", (cols * cell, rows * (cell + text_h)), "white")
    draw = ImageDraw.Draw(canvas)
    f_title, f_note = font(15), font(11)
    for i, (title, note, img) in enumerate(tiles):
        x, y = (i % cols) * cell, (i // cols) * (cell + text_h)
        canvas.paste(img.resize((cell - 10, cell - 10), Image.LANCZOS), (x + 5, y + 5))
        draw.text((x + 6, y + cell - 2), title[:30], fill="black", font=f_title)
        for j, line in enumerate((note[:40], note[40:80])):
            draw.text((x + 6, y + cell + 18 + j * 14), line, fill=(90, 90, 90), font=f_note)
    canvas.save(path, "JPEG", quality=85)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True, type=Path)
    ap.add_argument("--work", required=True, type=Path)
    ap.add_argument("--tag", required=True)
    args = ap.parse_args()

    shelf = json.loads((REPO / "tools" / "shelf.json").read_text())
    catalog = json.loads(args.base.read_text())
    year_now = dt.date.today().year
    originals = args.work / "originals"
    originals.mkdir(parents=True, exist_ok=True)

    slugs = [b["slug"] for b in catalog["books"]]
    missing = sorted(set(slugs) - set(shelf["books"]))
    extra = sorted(set(shelf["books"]) - set(slugs))
    if missing or extra:
        print(f"FAIL shelf.json and catalogue differ: missing {missing}, extra {extra}")
        return 1
    genres = {g["id"] for g in shelf["genres"]}

    # Every source, the chosen cover first, then candidates for the review sheet.
    sources: list[tuple[str, int, dict]] = []
    for slug in slugs:
        entry = shelf["books"][slug]
        if entry["genre"] not in genres:
            print(f"FAIL {slug}: unknown genre {entry['genre']}")
            return 1
        sources.append((slug, 0, entry["cover"]))
        for n, cand in enumerate(entry.get("cover_candidates", []), start=1):
            sources.append((slug, n, cand))

    info = commons_info([c["commons"] for _, _, c in sources if "commons" in c])

    problems, tiles, covers = [], [], {}
    for slug, n, cover in sources:
        if "commons" in cover:
            meta = info.get(cover["commons"], {"missing": True})
            if meta.get("missing"):
                problems.append(f"{slug}: {cover['commons']} not found on Commons")
                continue
            licence, page, url = meta["licence"], meta["page"], meta["thumb"]
        else:
            licence, page, url = cover["license"], cover["source_page"], cover["url"]
        why = licence_problem(cover, licence, year_now)
        if why:
            problems.append(f"{slug}{f' candidate {n}' if n else ''}: {why}")
            continue
        suffix = Path(urllib.parse.urlparse(url).path).suffix or ".img"
        local = originals / f"{slug}{f'-c{n}' if n else ''}{suffix}"
        if not local.exists():
            local.write_bytes(fetch(url))
            time.sleep(1)
        img = as_rgb(local.read_bytes())
        sq = square(img, cover.get("crop"))
        if sq.size[0] < MIN_SIDE and min(img.size) >= MIN_SIDE:
            problems.append(f"{slug}: crop leaves {sq.size[0]} px, below {MIN_SIDE}")
            continue
        label = slug.replace("_", " ") + (f" — candidate {n}" if n else "")
        tiles.append((label, f"{cover['credit']} · {licence}", sq))
        if n == 0:
            covers[slug] = (sq, licence, page, cover)

    if problems:
        print("FAIL — nothing written:")
        for p in problems:
            print("  ", p)
        return 1

    sheet(tiles, args.work / "sheet.jpg")

    out_dir = REPO / "covers"
    out_dir.mkdir(exist_ok=True)
    total = 0
    for book in catalog["books"]:
        slug = book["slug"]
        entry = shelf["books"][slug]
        sq, licence, page, cover = covers[slug]
        data = jpeg(sq)
        (out_dir / f"{slug}.jpg").write_bytes(data)
        total += len(data)
        book["genre"] = entry["genre"]
        book["summary"] = entry["summary"]
        book["author_info"] = entry["author"]
        if "translator" in entry:
            book["translator"] = entry["translator"]
        book["cover"] = {
            "asset": f"{slug}.jpg",
            "url": RELEASE_URL.format(tag=args.tag, name=f"{slug}.jpg"),
            "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
            "side": sq.size[0],
            "credit": cover["credit"],
            "artist": cover.get("artist"),
            "year": cover.get("year"),
            "license": licence,
            "source_page": page,
        }

    catalog["release_tag"] = args.tag
    catalog["generated_at"] = dt.datetime.now().replace(microsecond=0).isoformat()
    catalog["genres"] = shelf["genres"]
    catalog["totals"]["cover_bytes"] = total
    (REPO / "catalog.json").write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + "\n")

    sizes = sorted(c["cover"]["bytes"] for c in catalog["books"])
    print(f"OK {len(covers)} covers, {total / 1024:.0f} KB in all "
          f"(min {sizes[0] / 1024:.0f}, max {sizes[-1] / 1024:.0f} KB); "
          f"catalog.json {len((REPO / 'catalog.json').read_bytes()) / 1024:.0f} KB; "
          f"sheet {args.work / 'sheet.jpg'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
