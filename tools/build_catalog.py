#!/usr/bin/env python3
"""Build a book release from finished packages: catalog.json, covers/ and a folder of release assets.

Everything about a book's text comes from the manifest inside its package (title, counts, rights,
source); everything about its place on the shelf comes from tools/shelf.json. Nothing is typed twice.

  build_catalog.py --packages <dir of .sayfable> --base <published catalog.json> --out <dir> --tag books-v4

A cover with `ready` is already a square picture (--ready <dir>/<slug>.jpg); its licence and source page
were recorded when it was chosen. The other covers are the ones published before and are left as they are.
"""
import argparse
import datetime as dt
import hashlib
import io
import json
import re
import shutil
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_shelf as S                                                                    # noqa: E402
from PIL import Image                                                                      # noqa: E402


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser()
    for name in ("--packages", "--base", "--out", "--ready"):
        ap.add_argument(name, required=True, type=Path)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--gone", default="", help="books taken off the shelf on purpose, by slug, comma-separated")
    a = ap.parse_args()
    shelf = json.loads((S.REPO / "tools" / "shelf.json").read_text("utf-8"))
    base = json.loads(a.base.read_text("utf-8"))
    before = {b["slug"]: b for b in base["books"]}
    packages = {p.stem: p for p in sorted(a.packages.glob("*.sayfable"))}
    problems = [f"no card: {s}" for s in packages.keys() - shelf["books"].keys()]
    problems += [f"no package: {s}" for s in shelf["books"].keys() - packages.keys()]
    problems += [f"was published, now gone: {s}" for s in before.keys() - packages.keys() - set(a.gone.split(","))]
    known = {s["id"] for s in shelf["shelves"]}
    genres = {g["id"] for g in shelf["genres"]}
    if problems:
        print("FAIL", *problems, sep="\n  ")
        return 1
    a.out.mkdir(parents=True, exist_ok=True)
    books = []
    for slug, package in packages.items():
        card, raw = shelf["books"][slug], package.read_bytes()
        man = json.loads(zipfile.ZipFile(package).read("manifest.json"))
        info, rights, cover = man["book"], man["rights"], card["cover"]
        year = dt.date.today().year
        if info["slug"] != slug:
            problems.append(f"{slug}: the package calls itself {info['slug']}")
        if not (rights.get("us_public_domain") and rights["eu_public_domain_from"] <= year):
            problems.append(f"{slug}: not free in the US and EU: {rights}")
        if not set(card["shelves"]) <= known or card["genre"] not in genres:
            problems.append(f"{slug}: unknown shelf or genre")
        jpg = S.REPO / "covers" / f"{slug}.jpg"
        if "ready" in cover:
            jpg.write_bytes(S.jpeg(S.as_rgb((a.ready / cover["ready"]).read_bytes())))
            licence, page = cover["license"], cover["source_page"]
            why = None if cover.get("artist_died", 0) <= year - 71 else "artist died too late"
            if why or not licence.startswith(S.FREE_LICENCES):
                problems.append(f"{slug}: cover: {why or licence}")
        else:
            licence, page = before[slug]["cover"]["license"], before[slug]["cover"]["source_page"]
        picture = jpg.read_bytes()
        side = Image.open(io.BytesIO(picture)).size
        if side[0] != side[1] or ("ready" in cover and side[0] < S.MIN_SIDE):
            problems.append(f"{slug}: cover is {side}")
        url = lambda name: S.RELEASE_URL.format(tag=a.tag, name=name)                      # noqa: E731
        # A book in another language stands on the English shelf under its English title.
        book = {"slug": slug, "title": card.get("title", info["title"]), "author": {"Charlotte Bronte": "Charlotte Brontë", "Emily Bronte": "Emily Brontë", "Лев Толстой": "Leo Tolstoy", "Fyodor Dostoevsky (trans. Constance Garnett)": "Fyodor Dostoevsky"}
                .get(n := before.get(slug, info)["author"], n),
                "year_first_published": info["year_first_published"], "language": info["language"],
                "asset": package.name, "url": url(package.name), "mirrors": [], "bytes": len(raw), "sha256": digest(raw),
                "counts": man["counts"], "rights": rights,
                "source": before[slug]["source"] if slug in before else man["source"],
                "format_version": man["format_version"], "genre": card["genre"], "shelves": card["shelves"],
                "summary": card["summary"], "author_info": card["author"]}
        if man.get("editions") or slug == "A_Christmas_Carol":
            langs = sorted({m.group(1) for n in zipfile.ZipFile(package).namelist()
                            if (m := re.match(r"editions?/([a-z]{2,3})[/.]", n))})
            book["editions"] = langs
        original = info.get("original_title") or info["title"]
        if original.replace("'", "’") != book["title"].replace("'", "’"):
            book["original_title"] = original
        if "original_author" in card:                    # the author in the letters of the original: the shelf's search and card
            book["original_author"] = card["original_author"]
        if "translator" in card:
            book["translator"] = card["translator"]
        book["cover"] = {"asset": jpg.name, "url": url(jpg.name), "bytes": len(picture), "sha256": digest(picture),
                         "side": side[0], "credit": cover["credit"], "artist": cover.get("artist"),
                         "year": cover.get("year"), "license": licence, "source_page": page}
        for f, name in ((package, package.name), (jpg, jpg.name)):
            shutil.copyfile(f, a.out / name)
        books.append(book)
    if problems:
        print("FAIL", *problems, sep="\n  ")
        return 1
    total = lambda k: sum(b["counts"].get(k, 0) for b in books)                            # noqa: E731
    catalog = {**base, "release_tag": a.tag, "generated_at": dt.datetime.now().isoformat(timespec="seconds"),
               "totals": {"books": len(books), "bytes": sum(b["bytes"] for b in books),
                          **{k: total(k) for k in ("paragraphs", "episodes", "characters", "speech_spans")},
                          "cover_bytes": sum(b["cover"]["bytes"] for b in books)},
               "books": books, "genres": shelf["genres"], "shelves": shelf["shelves"]}
    text = json.dumps(catalog, ensure_ascii=False, indent=2) + "\n"
    (S.REPO / "catalog.json").write_text(text, "utf-8")
    (a.out / "catalog.json").write_text(text, "utf-8")
    print(catalog["totals"], len(list(a.out.iterdir())), "assets")
    return 0


if __name__ == "__main__":
    sys.exit(main())
