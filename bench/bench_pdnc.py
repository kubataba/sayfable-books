#!/usr/bin/env python3
"""Compare our speaker attribution with the human annotation in PDNC.

Project Dialogism Novel Corpus (Vishnubhotla, Hammond & Hirst, LREC 2022) — 22 novels whose
quotations were annotated by people: speaker, addressee, spans. Seven of them are in this
corpus, so "how good is the markup" need not be argued — it can be measured.

What is counted:
  found    — the share of their quotations we located in OUR text (editions differ, so some do
             not match verbatim; that is a limit of the measurement, not our error)
  agreed   — the share of found quotations where our speaker equals theirs, comparing alias
             SETS from both sides (their `Aliases`, our `members`/`same_as`)
  silent   — the quotation was located but we named no speaker at all

Usage:  python3 bench_pdnc.py --fetch                 (download PDNC data from its authors)
        python3 bench_pdnc.py OliverTwist Oliver_Twist
        python3 bench_pdnc.py --all
"""
import ast
import csv
import gzip
import json
import os
import re
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
CORPUS_DIR = os.path.join(REPO, "corpus")
PDNC_DIR = os.environ.get("PDNC_DIR", os.path.join(CORPUS_DIR, "bench", "pdnc"))

# their folder -> our book
PAIRS = [
    ("OliverTwist", "Oliver_Twist"),
    ("Emma", "Emma"),
    ("PrideAndPrejudice", "Pride_and_Prejudice"),
    ("TheAgeOfInnocence", "The_Age_of_Innocence"),
    ("TheAwakening", "The_Awakening"),
    ("TheSignOfTheFour", "The_Sign_of_the_Four"),
    ("ThePictureOfDorianGray", "The_Picture_of_Dorian_Gray"),
]

PREFIX = 24          # key length used to locate a quotation inside our text
MIN_QUOTE = 12       # shorter ones are skipped: "Yes!" occurs everywhere and proves nothing


def norm(s):
    """One shape for texts from different editions: quotes, dashes, spaces, case."""
    s = unicodedata.normalize("NFKC", s or "")
    for a, b in [("“", '"'), ("”", '"'), ("‘", "'"), ("’", "'"), ("—", "-"), ("–", "-"),
                 (" ", " ")]:
        s = s.replace(a, b)
    # Diacritics are stripped: "Léonce Pontellier" and "Leonce Pontellier" are one person, not
    # two different answers. Without this the comparison counted 74 false mismatches in two books.
    s = "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))
    s = re.sub(r"[^\w\s'\"-]", " ", s.lower())
    return re.sub(r"\s+", " ", s).strip()


def our_book(book):
    """-> (paragraph text keyed by "chapter.paragraph", markup)

    The text used is THE ONE the markup was made against, not whatever happens to be at hand:
    for packaged books that is the package, for older ones `marked/*.say.gz`. The difference is
    not theoretical — a dry run leaves a converter-made copy with different paragraph numbering
    in `marked/`, and the comparison would silently match speakers by someone else's numbers.
    """
    sys.path.insert(0, HERE)
    from publish_book import content_digest
    enr_dir = os.path.join(CORPUS_DIR, "markup", book)
    want = None
    if os.path.exists(os.path.join(enr_dir, "enrichment.json")):
        want = json.load(open(os.path.join(enr_dir, "enrichment.json"))).get("content_sha256")
    say = None
    for path in (os.path.join(CORPUS_DIR, "packages", "%s.sayfable" % book),
                 os.path.join(CORPUS_DIR, "packages", "%s.sayfable" % book)):
        if os.path.exists(path):
            from build_package import read_package_say
            cand = read_package_say(path)
            if want is None or content_digest(cand) == want:
                say = cand
            break
    if say is None:
        gz = os.path.join(CORPUS_DIR, "marked", "%s.say.gz" % book)
        say = json.loads(gzip.decompress(open(gz, "rb").read()).decode("utf-8"))
    text = {}
    for ci, seg in enumerate(sorted(say["segments"], key=lambda x: x["order_index"])):
        for el in sorted(seg["elements"], key=lambda x: x["order_index"]):
            text["%d.%d" % (ci, el["order_index"])] = el.get("text_content") or ""
    # The markup directory is named after the book TITLE, not the corpus file name:
    # "The Awakening, and Selected Short Stories" -> `The_Awakening__and_Selected_Short_Storie`.
    # The title is read from the marked file itself — the very file the markup was made from.
    sys.path.insert(0, os.path.join(HERE, "pipeline"))
    from unit_store import slug
    d = os.path.join(CORPUS_DIR, "markup", book)
    if not os.path.exists(os.path.join(d, "enrichment.json")):
        d = os.path.join(CORPUS_DIR, "markup", slug(say["object"].get("title") or book))
    enr = json.load(open(os.path.join(d, "enrichment.json")))
    return text, enr


def our_alias_map(enr):
    """any spelling of ours (lowercased) -> canonical name, resolving `same_as`."""
    canon, same, members = {}, {}, {}
    for e in enr.get("entities", []):
        c = e.get("canonical")
        if not c:
            continue
        same[c] = e.get("same_as")
        members[c] = {norm(m) for m in [c] + list(e.get("members") or [])}
        for m in members[c]:
            canon[m] = c

    def resolve(c, depth=0):
        nxt = same.get(c)
        return c if (not nxt or depth > 4) else resolve(nxt, depth + 1)

    # -> spelling -> the set of ALL our spellings of that person (with `same_as` resolved)
    out = {}
    for spelling, c in canon.items():
        head = resolve(c)
        names = set(members.get(head, set())) | members.get(c, set()) | {norm(head)}
        out[spelling] = names
    return out


def their_alias_map(folder):
    """their spelling -> the SET of all spellings of that person.

    Main names cannot be compared directly: the two sides pick different ones. In The Age of
    Innocence theirs is "Miss Welland" and ours is "May Welland" — 115 false mismatches on
    nothing. The question being measured is whether we named THE SAME PERSON, so alias sets are
    compared, not their representatives.
    """
    out = {}
    path = os.path.join(PDNC_DIR, folder, "character_info.csv")
    for row in csv.DictReader(open(path)):
        names = {norm(row["Main Name"])}
        try:
            names |= {norm(a) for a in ast.literal_eval(row["Aliases"])}
        except Exception:
            pass
        names.discard("")
        for n in names:
            out[n] = names
    return out


TITLES = {"mr", "mrs", "miss", "ms", "dr", "doctor", "sir", "lady", "lord", "madame", "mme",
          "m", "master", "mister", "colonel", "captain", "aunt", "uncle"}


def same_person(a_names, b_names):
    """Is this a typo in one of the two alias sets?

    In PDNC's Age of Innocence the person is recorded as {'Miss Welland', 'May Wellend'} — the
    second form has a typo, and our "May Welland" misses the set by one letter. That produced
    115 false mismatches, three quarters of all mismatches in that book.

    The rule is deliberately narrow, not "looks similar, must be the same": "Mr. Welland" and
    "Mrs. Welland" also differ by one letter and are different people. So the names must agree
    in word count and in every word but one; the differing word must not be an honorific
    (mr/mrs/miss/…), and it must be within a single edit.
    """
    def close(x, y):
        if abs(len(x) - len(y)) > 1:
            return False
        if x == y:
            return True
        # Levenshtein distance <= 1 without a matrix: one insert / delete / substitute
        if len(x) == len(y):
            return sum(1 for p, q in zip(x, y) if p != q) == 1
        short, long = (x, y) if len(x) < len(y) else (y, x)
        for i in range(len(long)):
            if long[:i] + long[i + 1:] == short:
                return True
        return False

    for a in a_names:
        for b in b_names:
            ta, tb = a.split(), b.split()
            if len(ta) != len(tb) or not ta:
                continue
            diff = [(x, y) for x, y in zip(ta, tb) if x != y]
            if len(diff) == 1 and diff[0][0] not in TITLES and diff[0][1] not in TITLES \
                    and close(*diff[0]):
                return True
    return False


def build_index(text):
    """normalised paragraph prefix -> paragraph keys (a quotation is searched inside a paragraph)."""
    idx = {}
    for key, raw in text.items():
        n = norm(raw)
        for i in range(0, max(len(n) - PREFIX, 0) + 1):
            idx.setdefault(n[i:i + PREFIX], []).append(key)
    return idx


def bench(folder, book, verbose=False):
    text, enr = our_book(book)
    ours = enr.get("paragraph_speakers") or {}
    inline = enr.get("inline_speech") or {}
    our_alias = our_alias_map(enr)
    their_alias = their_alias_map(folder)
    idx = build_index(text)

    # our per-quote attributions inside a paragraph are finer than "speaker of the paragraph"
    inline_by_par = {}
    for key, items in inline.items():
        for it in items:
            for sp in it.get("spans") or []:
                if sp.get("speaker") and sp.get("text"):
                    inline_by_par.setdefault(key, []).append((norm(sp["text"]), sp["speaker"]))

    stats = dict(total=0, found=0, agree=0, silent=0, disagree=0)
    confusion = {}
    rows = list(csv.DictReader(open(os.path.join(PDNC_DIR, folder, "quotation_info.csv"))))
    for q in rows:
        # `quoteText` concatenates all fragments of a quotation, and the fragments are split by
        # a narrative tag ("…!" he said, "…") — no edition contains that string. Search by the
        # longest FRAGMENT instead.
        qt = q.get("quoteText") or ""
        try:
            parts = ast.literal_eval(q.get("subQuotationList") or "[]")
            if parts:
                qt = max(parts, key=len)
        except Exception:
            pass
        n = norm(qt)
        if len(n) < MIN_QUOTE:
            continue
        stats["total"] += 1
        cands = idx.get(n[:PREFIX])
        if not cands:
            continue
        par = next((k for k in cands if n[:PREFIX * 2] in norm(text[k])), cands[0])
        stats["found"] += 1

        mine = None
        for span_text, speaker in inline_by_par.get(par, []):
            if span_text and (span_text in n or n[:40] in span_text):
                mine = speaker
                break
        if mine is None:
            mine = ours.get(par)
        if not mine:
            stats["silent"] += 1
            continue

        theirs = q.get("speaker") or ""
        mine_names = our_alias.get(norm(mine), {norm(mine)})
        their_names = their_alias.get(norm(theirs), {norm(theirs)})
        if mine_names & their_names or same_person(mine_names, their_names):
            stats["agree"] += 1
        else:
            stats["disagree"] += 1
            confusion[(theirs, mine)] = confusion.get((theirs, mine), 0) + 1
            if verbose and stats["disagree"] <= 5:
                print("    theirs \"%s\" != ours \"%s\" | %s" % (theirs, mine, qt[:60]))

    return stats, confusion


def report(folder, book, verbose=False):
    s, conf = bench(folder, book, verbose)
    f, a = s["found"], s["agree"]
    pct = lambda x, y: (100.0 * x / y) if y else 0.0
    print("%-22s quotations %5d | found %5d (%4.1f%%) | agreed %5d (%4.1f%% of found) "
          "| silent %4d (%4.1f%%)"
          % (book, s["total"], f, pct(f, s["total"]), a, pct(a, f), s["silent"],
             pct(s["silent"], f)))
    if verbose:
        top = sorted(conf.items(), key=lambda kv: -kv[1])[:8]
        for (theirs, mine), n in top:
            print("      %4dx theirs \"%s\" -> ours \"%s\"" % (n, theirs, mine))
    return s


RAW = "https://raw.githubusercontent.com/Priya22/project-dialogism-novel-corpus/master/data"


def fetch():
    """Download the PDNC data. It is not redistributed here: it is someone else's corpus and its
    repository states no licence. A link to the source is all we may keep."""
    import urllib.request
    for folder, _book in PAIRS:
        d = os.path.join(PDNC_DIR, folder)
        os.makedirs(d, exist_ok=True)
        for f in ("quotation_info.csv", "character_info.csv"):
            path = os.path.join(d, f)
            if os.path.exists(path):
                continue
            urllib.request.urlretrieve("%s/%s/%s" % (RAW, folder, f), path)
            print("  downloaded %s/%s" % (folder, f))
    print("PDNC data in %s" % PDNC_DIR)


if __name__ == "__main__":
    if "--fetch" in sys.argv:
        fetch()
        sys.exit(0)
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    verbose = "-v" in sys.argv or "--verbose" in sys.argv
    pairs = PAIRS if ("--all" in sys.argv or not args) else [(args[0], args[1])]
    tot = dict(total=0, found=0, agree=0, silent=0)
    for folder, book in pairs:
        if not os.path.isdir(os.path.join(PDNC_DIR, folder)):
            print("%-22s no PDNC data (%s)" % (book, folder))
            continue
        s = report(folder, book, verbose)
        for k in tot:
            tot[k] += s[k]
    if len(pairs) > 1 and tot["found"]:
        print("-" * 100)
        print("%-22s quotations %5d | found %5d (%4.1f%%) | agreed %5d (%4.1f%%) | silent %4d"
              % ("TOTAL", tot["total"], tot["found"], 100.0 * tot["found"] / tot["total"],
                 tot["agree"], 100.0 * tot["agree"] / tot["found"], tot["silent"]))
