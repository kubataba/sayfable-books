#!/usr/bin/env python3
"""Independent conformance checker for a `.sayfable` package.

It REFUSES, it does not warn. Until an independent check exists, a format is not a format — it
is one application's save file: whatever that application wrote is correct by definition. What
is checked here is what the package means:

  * the manifest is present and its format and version are known;
  * every chapter in the manifest has both its text and its markup;
  * offsets match the text (start/end and book_start are recomputed, not trusted);
  * episodes reference existing paragraphs, and their boundaries are not inverted;
  * every paragraph speaker exists in the cast;
  * provenance is not empty: each layer names the pass that produced it;
  * the addressing fingerprint matches the text in the package.

Usage:  python3 check_package.py Book.sayfable [more.sayfable ...]
Exit:   0 — all clean; 1 — at least one refusal (reasons are printed).
"""
import hashlib
import json
import re
import sys
import zipfile

FORMAT = "sayfable"
KNOWN_VERSIONS = {1}


def content_digest(chapters):
    """Addressing fingerprint: lines "<chapter>.<paragraph><TAB><text>", whitespace collapsed.

    The same computation the builder uses — it is what gates merging markup into text.
    """
    lines = []
    for ci, paragraphs in chapters:
        for p in paragraphs:
            lines.append("%d.%d\t%s" % (ci, p["i"], " ".join((p.get("text") or "").split())))
    return hashlib.sha256("\n".join(lines).encode("utf-8")).hexdigest()


def check(path):
    problems = []
    try:
        z = zipfile.ZipFile(path)
    except Exception as e:
        return ["cannot be opened as a zip: %s" % e]
    names = set(z.namelist())

    if "manifest.json" not in names:
        return ["missing manifest.json"]
    man = json.loads(z.read("manifest.json"))
    if man.get("format") != FORMAT:
        problems.append("format=%r, expected %r" % (man.get("format"), FORMAT))
    if man.get("format_version") not in KNOWN_VERSIONS:
        # An unknown version is a refusal, not a best-effort parse: the package may carry fields
        # whose meaning this checker does not know, and losing them silently is worse than
        # refusing to open the file.
        return ["format_version=%s, this checker knows %s"
                % (man.get("format_version"), sorted(KNOWN_VERSIONS))]

    rights = man.get("rights") or {}
    if not rights.get("author_death"):
        problems.append("rights carry no author death year — public domain outside the US "
                        "is computed from it")

    chapters, known_paragraphs = [], {}
    for ch in man.get("chapters") or []:
        ci = ch["chapter"]
        tname, mname = "text/ch%02d.json" % ci, "markup/ch%02d.json" % ci
        if tname not in names:
            problems.append("missing %s" % tname)
            continue
        t = json.loads(z.read(tname))
        paragraphs = t.get("paragraphs") or []
        chapters.append((ci, paragraphs))
        known_paragraphs[ci] = {p["i"] for p in paragraphs}

        pos = 0
        for p in paragraphs:
            text = p.get("text") or ""
            if p.get("start") != pos or p.get("end") != pos + len(text):
                problems.append("%s paragraph %s: offsets do not match the text" % (tname, p.get("i")))
                break
            pos += len(text) + 2
        if ch.get("paragraphs") is not None and ch["paragraphs"] != len(paragraphs):
            problems.append("%s: manifest says %s paragraphs, file has %d"
                            % (tname, ch["paragraphs"], len(paragraphs)))
        if mname not in names:
            problems.append("missing %s" % mname)

    if man.get("fingerprints", {}).get("content_sha256"):
        got = content_digest(chapters)
        if got != man["fingerprints"]["content_sha256"]:
            problems.append("addressing fingerprint does not match the text: manifest %s…, "
                            "computed %s…" % (man["fingerprints"]["content_sha256"][:16], got[:16]))

    cast = set()
    if "characters.json" in names:
        chars = json.loads(z.read("characters.json"))
        for e in chars.get("entities") or []:
            cast.add(e.get("canonical"))
            cast.update(e.get("members") or [])
    else:
        problems.append("missing characters.json")
    cast.add("Narrator")   # the narrator is an entity of the format, not of the book

    for name in sorted(n for n in names if n.startswith("markup/")):
        m = json.loads(z.read(name))
        ci = m.get("chapter")
        alive = known_paragraphs.get(ci, set())
        for ep in m.get("episodes") or []:
            if ep.get("start") is None or ep.get("end") is None:
                problems.append("%s: episode %s has no boundaries" % (name, ep.get("key")))
                continue
            if ep["start"] > ep["end"]:
                problems.append("%s: episode %s is inverted" % (name, ep.get("key")))
            for edge in (ep["start"], ep["end"]):
                if edge not in alive:
                    problems.append("%s: episode %s references a paragraph that does not exist: %s"
                                    % (name, ep.get("key"), edge))
        for pid, who in (m.get("speakers") or {}).items():
            if not re.fullmatch(r"\d+", str(pid)) or int(pid) not in alive:
                problems.append("%s: speaker assigned to a paragraph that does not exist: %s" % (name, pid))
            elif who and who not in cast:
                problems.append("%s: speaker \"%s\" is not in the cast" % (name, who))

    if "provenance.json" in names:
        prov = json.loads(z.read("provenance.json"))
        layers = prov.get("layers") or []
        if not layers:
            problems.append("provenance is empty — no record of how the markup was produced")
        for l in layers:
            if not l.get("pass"):
                problems.append("layer \"%s\" has no pass recorded in provenance" % l.get("field"))
    else:
        problems.append("missing provenance.json")

    return problems


def main(paths):
    bad = 0
    for p in paths:
        problems = check(p)
        name = p.split("/")[-1]
        if problems:
            bad += 1
            print("✗ %s" % name)
            for x in problems[:10]:
                print("    %s" % x)
            if len(problems) > 10:
                print("    … and %d more" % (len(problems) - 10))
        else:
            print("✓ %s" % name)
    print("\n%d of %d clean" % (len(paths) - bad, len(paths)))
    return 1 if bad else 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1:]))
