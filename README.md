# sayfable-books

**31 public-domain novels with machine-made structural markup** — scenes, speakers, cast,
narrators — in the open `.sayfable` format.

Speaker attribution measured against human annotation
([PDNC](https://github.com/Priya22/project-dialogism-novel-corpus), LREC 2022):
**96.2% agreement on 7,013 quotations** across seven books. See [Benchmark](https://github.com/kubataba/sayfable-books#benchmark).

```
Books  31   ·   52,850 paragraphs   ·   5,698 scenes   ·   1,757 characters
             14,513 speech spans    ·   10.6 MB for the whole corpus
```

Books are **release assets**, not repository files. Start from the catalogue — it lists every
book with its size, `sha256` and two download addresses:

```bash
curl -L https://github.com/kubataba/sayfable-books/releases/latest/download/catalog.json -o catalog.json
curl -LO https://github.com/kubataba/sayfable-books/releases/download/books-v2/Dracula.sayfable
```

The same file is archived on Zenodo and can be fetched from there instead:

```bash
curl -L "https://zenodo.org/records/22160196/files/Dracula.sayfable?download=1" -o Dracula.sayfable
```

**Both addresses are equal, not primary and backup.** Zenodo keeps the file permanently and under
a DOI; the GitHub release serves it quickly. Switching between them is safe because `sha256` in
the catalogue verifies the *file*, not the source.

`releases/latest/download/catalog.json` is a **stable address**: it did not change when
`books-v2` was published, so a downloader written for `books-v1` keeps working. The catalogue itself names
the release it describes (`release_tag`) and carries both DOIs.

---

## What this is — and what it is not

`.sayfable` is **not** a bag of statistical features and not a "semantic analysis". It is the
structure of a book, read out and written down:

- **scenes** — label, boundaries in paragraphs, a passport (who, where, when, what it leads to,
  causal weight) and mood from a closed vocabulary;
- **speakers** — who says each paragraph and each quote inside a paragraph, with character
  offsets;
- **cast** — people with aliases, gender, age band and importance; relations between them with
  polarity and the point where they change; character cards;
- **narrator** of every chapter, and a profile of the book's narrator;
- **chapter weight** for the plot, key paragraphs, and a **book card** — plot type, arc,
  protagonist, fortune curve.

**There are no retellings — only references.** A character card does not describe an appearance
in words; it points at the paragraphs where the book describes it. The package therefore never
competes with the book and never replaces it.

Every layer carries **provenance**: which pass produced it, which model, how many units and with
what parse status, the prompt fingerprint, first and last call time, cost, and whether the answer
hit the output ceiling. That is what lets you judge the markup instead of trusting it.

---

## Format specification (`.sayfable` v1)

A ZIP container:

```
manifest.json          book, rights, source provenance, fingerprints, table of contents
text/chNN.json         paragraphs of one chapter, with character offsets
markup/chNN.json       episodes, speakers, quotes, chapter narrator, chapter weight
characters.json        cast, aliases, relations, cards, book card
provenance.json        how each layer was produced
```

### `manifest.json`

| field | meaning |
|---|---|
| `format` | always `"sayfable"` |
| `format_version` | `1`. **A reader MUST refuse an unknown version** rather than parse what it can |
| `book` | `slug`, `title`, `author`, `language`, `year_first_published` |
| `rights` | `author_death`, `translator_death`, `us_public_domain`, `eu_public_domain_from`, `spain_public_domain_from`, `jurisdiction` — the year from which the book is free in that jurisdiction |
| `source` | where the text came from: `gutenberg_id`, `url`, `sha256`, `downloaded_at` |
| `fingerprints.content_sha256` | **addressing fingerprint** — sha256 over lines `"<chapter>.<paragraph>\t<text>"` with whitespace collapsed. Markup is valid only for text with this fingerprint |
| `counts` | chapters, paragraphs, episodes, characters, speech spans |
| `chapters[]` | `chapter`, `title`, `paragraphs`, `chars`, `book_start` — the table of contents, so a reader finds the file it needs without unpacking the rest |

### `text/chNN.json`

```json
{"chapter": 1, "title": "II The Machine", "chars": 25302,
 "paragraphs": [{"i": 0, "start": 0, "end": 438, "book_start": 25304, "text": "…"}]}
```

- `i` — paragraph number inside the chapter. The pair `chapter.paragraph` is the address the
  whole markup uses.
- `start`/`end` — **offsets in characters** from the start of the chapter; `book_start` from the
  start of the book (paragraphs are joined by `\n\n`). An offset survives an edit to a
  neighbouring paragraph; the book fingerprint does not.
- Text is normalised: single line breaks are collapsed to spaces, paragraphs split on blank
  lines. A chapter with no blank lines at all is split into groups of five sentences.

### `markup/chNN.json`

```json
{"chapter": 1,
 "episodes": [{"key": "1.0-7", "start": 0, "end": 7,
               "label": "Starkfield street, night", "reason": "start",
               "tags": ["romantic", "suspense"],
               "passport": {"who": ["Ethan Frome"], "where": "Starkfield street",
                            "when": "same evening", "leads_to": "sets up jealousy",
                            "causal_weight": 0.5},
               "skeleton": ["1.0", "1.1", "1.4"]}],
 "speakers": {"15": "Zeena Frome", "18": "Ethan Frome"},
 "speech": [{"paragraph": 2, "sentence": "\u201c…\u201d he thought.",
             "spans": [{"speaker": "Ethan Frome", "text": "…", "start": 300, "end": 341}]}],
 "narrator": null, "weight": {"label": "Introduces Ethan", "weight": 0.3}, "reference": null}
```

- **`episodes`** — scenes as the model sees them. `key` is `chapter.start-end`, boundaries are
  inclusive paragraph numbers. `tags` come from a closed vocabulary (`comic`, `conflict`,
  `reflective`, `romantic`, `suspense`, `tragic`).
- **`speakers`** — the speaker of a paragraph: key is the paragraph number as a string, value is
  a canonical name from `characters.json`.
- **`speech`** — quotes inside a paragraph, with offsets inside that paragraph.
- **`narrator`** — the chapter's narrator; **`weight`** — how much the chapter carries the plot;
  **`reference`** — what a reader must know to follow this chapter.

**Meaningful emptiness.** `narrator: null` means *omniscient narrator* — an answer, not a gap.
An empty `tags: []` means *asked, none of the six fit* — not *not asked*. A reader must not
collapse the two.

**The narrator is an entity.** Where the narrator speaks, the speaker is `"Narrator"`, and that
name is declared in `characters.json` like any other.

### `characters.json`

- **`entities[]`** — `canonical`, `members` (all spellings), `same_as` (alias of another person),
  `gender`, `ageBand`, `importance` (`major`/`supporting`/`minor`), `type`
  (`person`/`place`/`org`).
- **`cards`** — per person: appearance, habits, history, arc, occupation — each as **references
  to paragraphs**, not prose.
- **`relations[]`** — `a`, `b`, `kind`, `polarity`, `polarity_start`, `changed`, `paragraphs`.
- **`narrator`** — the book narrator's profile; **`book`** — the book card: plot type, arc,
  protagonist, fortune curve, anchor paragraphs.

### `provenance.json`

```json
{"produced_by": {"tool": "sayfable-corpus", "pipeline_passes": ["A", "B", "…"]},
 "layers": [{"field": "paragraph_speakers", "address": "paragraph", "pass": "B",
             "model": "deepseek-chat", "units": {"total": 10, "by_status": {"ok": 10}},
             "prompt_sha256": ["12b05538dfb6"], "cost_usd": 0.0109,
             "per_unit": {"ch0": {"status": "ok", "at": "…", "truncated": false}}}]}
```

Provenance is generated from the same table that assembles the markup, so it cannot drift from
the content. Raw model answers are **not** shipped: they contain whole chapters of the book.

---

## Books

| Book | Author | Year | PG | Ch | Paragraphs | Scenes | Cast | Speech | Size | Jurisdiction |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| Jane Eyre | Charlotte Bronte | 1847 | 1260 | 46 | 4076 | 309 | 61 | 726 | 0.68 MB | US+EU+UK |
| Crime and Punishment | Fyodor Dostoevsky (trans. Constance Garnett) | 1866 | 2554 | 48 | 3924 | 256 | 55 | 1098 | 0.69 MB | US+EU, Spain from 2027 |
| Great Expectations | Charles Dickens | 1861 | 1400 | 59 | 3834 | 370 | 53 | 1199 | 0.68 MB | US+EU+UK |
| Oliver Twist | Charles Dickens | 1838 | 730 | 53 | 3834 | 339 | 58 | 1998 | 0.66 MB | US+EU+UK |
| Tess of the d'Urbervilles | Thomas Hardy | 1891 | 110 | 60 | 3260 | 366 | 55 | 750 | 0.58 MB | US+EU+UK |
| Moby Dick; Or, The Whale | Herman Melville | 1851 | 2701 | 137 | 2523 | 445 | 61 | 342 | 0.79 MB | US+EU+UK |
| Emma | Jane Austen | 1815 | 158 | 55 | 2320 | 237 | 54 | 450 | 0.54 MB | US+EU+UK |
| Pride and Prejudice | Jane Austen | 1813 | 1342 | 61 | 2222 | 365 | 61 | 384 | 0.47 MB | US+EU+UK |
| Adventures of Huckleberry Finn | Mark Twain | 1884 | 76 | 44 | 2186 | 248 | 59 | 189 | 0.37 MB | US+EU+UK |
| Dracula | Bram Stoker | 1897 | 345 | 27 | 2093 | 269 | 58 | 254 | 0.46 MB | US+EU+UK |
| A Portrait of the Artist as a Young Man | James Joyce | 1916 | 4217 | 12 | 2085 | 115 | 54 | 686 | 0.28 MB | US+EU+UK |
| The Age of Innocence | Edith Wharton | 1920 | 541 | 34 | 2073 | 163 | 56 | 575 | 0.40 MB | US+EU+UK |
| Wuthering Heights | Emily Bronte | 1847 | 768 | 34 | 1942 | 199 | 41 | 881 | 0.45 MB | US+EU+UK |
| The Late Tenant | Louis Tracy (as Gordon Holmes); possible co-author M. P. Shiel | 1906 | 35691 | 22 | 1674 | 137 | 60 | 490 | 0.26 MB | US+EU, Spain from 2028 |
| The Great Gatsby | F. Scott Fitzgerald | 1925 | 64317 | 10 | 1635 | 91 | 51 | 444 | 0.20 MB | US+EU+UK |
| The Picture of Dorian Gray | Oscar Wilde | 1890 | 174 | 21 | 1503 | 103 | 91 | 531 | 0.28 MB | US+EU+UK |
| Treasure Island | Robert Louis Stevenson | 1883 | 120 | 35 | 1388 | 207 | 60 | 549 | 0.28 MB | US+EU+UK |
| The Awakening, and Selected Short Stories | Kate Chopin | 1899 | 160 | 46 | 1375 | 236 | 61 | 330 | 0.27 MB | US+EU+UK |
| The Red Badge of Courage | Stephen Crane | 1895 | 73 | 24 | 969 | 121 | 36 | 193 | 0.18 MB | US+EU+UK |
| The War of the Worlds | H. G. Wells | 1898 | 36 | 28 | 889 | 208 | 61 | 41 | 0.21 MB | US+EU, Spain from 2027 |
| The Scarlet Letter | Nathaniel Hawthorne | 1850 | 25344 | 26 | 827 | 115 | 59 | 301 | 0.29 MB | US+EU+UK |
| Silas Marner | George Eliot | 1861 | 550 | 22 | 813 | 91 | 46 | 356 | 0.25 MB | US+EU+UK |
| The Turn of the Screw | Henry James | 1898 | 209 | 25 | 788 | 69 | 20 | 80 | 0.16 MB | US+EU+UK |
| Mrs. Dalloway | Virginia Woolf | 1925 | 71865 | 9 | 780 | 78 | 61 | 266 | 0.21 MB | US+EU+UK |
| The Sign of the Four | Arthur Conan Doyle | 1890 | 2097 | 13 | 774 | 66 | 61 | 326 | 0.16 MB | US+EU+UK |
| Frankenstein | Mary Shelley | 1818 | 84 | 28 | 764 | 175 | 60 | 87 | 0.25 MB | US+EU+UK |
| Ethan Frome | Edith Wharton | 1911 | 4517 | 10 | 739 | 66 | 39 | 261 | 0.13 MB | US+EU+UK |
| A Christmas Carol | Charles Dickens | 1843 | 46 | 9 | 715 | 54 | 30 | 294 | 0.12 MB | US+EU+UK |
| The Strange Case of Dr. Jekyll and Mr. Hyde | Robert Louis Stevenson | 1886 | 43 | 10 | 339 | 71 | 25 | 186 | 0.10 MB | US+EU+UK |
| The Time Machine | H. G. Wells | 1895 | 35 | 17 | 308 | 83 | 59 | 85 | 0.12 MB | US+EU, Spain from 2027 |
| Heart of Darkness | Joseph Conrad | 1899 | 219 | 6 | 198 | 46 | 61 | 161 | 0.12 MB | US+EU+UK |

**Four books are not yet free in Spain**: *Crime and Punishment* (Garnett translation),
*The Time Machine* and *The War of the Worlds* from 2027, *The Late Tenant* from 2028. The `rights` block is in every package and in
`catalog.json`, so a distributor can decide **before** downloading. Public domain is determined
by US law; outside the US the `rights` fields apply, and the decision is the distributor's.

### Known limits

- **The cast list is capped per book.** Books marked before 16.08.2026 hit a ceiling of 60
  names; the ceiling is now 90. Counting the narrator, six books sit exactly at 61 and one at
  91 — for those, the cast is truncated, not complete.
- **Unnamed speakers were under-covered; `books-v2` fixes this at paragraph level only.** Where
  a book identifies a speaker only by description ("the artilleryman", "the tattered soldier"),
  the pipeline kept the narrator and dropped the rest. The v2 revision added those characters by
  hand — *The War of the Worlds* went from 203 attributed paragraphs to 297, and its cast from
  61 names to 72. The **quotation-level** layer was not re-run: that same book still carries only
  41 speech spans. Paragraph-level attribution and quotation-level spans are separate layers, and
  only the first was revised.
- **Crowd speech is deliberately left unattributed.** Where the text names no speaker ("said
  one", "cried some one"), or the line is a newspaper headline or an epigraph, no speaker is
  recorded. This is a property of the novels, not a gap: it accounts for most of the 4.9% of
  dialogue lines that carry no speaker.
- **Scene cohesion (`sceneScore`) is not shipped.** It is computed from embedding distances,
  which the package deliberately does not carry; a consumer computes its own.

---

## What changed in `books-v2`

Paragraph-level speaker attribution was revised by hand across **16 of the 31 novels**: 823
attributions added and 90 previously unregistered speaking characters introduced. Corpus-wide,
the share of dialogue lines carrying a speaker rose from **92.4% to 95.1%**.

The distribution is uneven, and that is itself the finding. Four novels account for two thirds
of the additions, and in each the cause was the same: **a character who speaks at length but was
absent from the cast list**, leaving one whole side of a dialogue unattributed.

| Novel | Attribution | Added | What was missing |
|---|---|---:|---|
| *Frankenstein* | 54% → **97%** | 134 | the Creature — the speaker of chapters 11–16 |
| *The War of the Worlds* | 39% → **80%** | 94 | the artilleryman and the curate; the cast listed ten astronomers from the opening chapters and neither of the narrator's two principal interlocutors |
| *Moby-Dick* | 78% → **91%** | 132 | Fleece, Archy, Cabaco and six others; the "Extracts" front matter marked as narration |
| *A Portrait of the Artist* | 81% → **88%** | 73 | the rector, the dean, the director and three schoolfellows |
| *A Christmas Carol* | 86% → **91%** | 23 | the portly gentleman, Fan, the turkey boy, two husbands |
| *The Red Badge of Courage* | 74% → **80%** | 11 | the tattered soldier, in chapter 9 |
| *Crime and Punishment* | 87% → **92%** | 130 | Alyona Ivanovna, the pawnbroker whose murder is the plot; the police officers; the tavern scene of the student and the officer |
| *Oliver Twist* | 93% → **95%** | 52 | Kags, the gentleman in the white waistcoat, the turnkey, the bookstall keeper |
| eight more | +1…+3 points | 174 | Huckleberry Finn, Great Expectations, Jane Eyre, Tess, Dracula, The Great Gatsby, The Scarlet Letter, The Age of Innocence |
| fifteen novels | unchanged | 0 | attribution was already 95–100% complete |

**Method.** Candidate gaps were located mechanically — a paragraph containing quoted speech but
carrying no speaker — then a language model was asked who speaks each one, given the surrounding
passage and the book's cast list. Every candidate was then read by a human editor in context and
accepted or rejected. Between a quarter and a half of the model's candidates were rejected at
that stage, most often because the paragraph was narration with a quotation embedded in it, or
because the speaker named was the nearest registered character rather than the right one. Nothing
was applied automatically.

Each revision is recorded inside the package it changed, in `provenance.json`:

```json
"corrections": [
  {"at": "2026-08-28", "prompt": "333", "paragraph_speakers_added": 75,
   "characters_added": 5, "method": "hybrid: modernbert-qa + deepseek-chat + human review"}
]
```

The format is unchanged (`format_version: 1`), as is the quotation-level layer (14,513 spans).

---

## What changed in `books-v3`

A catalogue release: **the packages are unchanged** and are still served from `books-v2` (their
`url` and `sha256` in `catalog.json` point there). `books-v3` adds what a reader needs to choose a
book before downloading it:

- **covers** — 31 square JPEGs, 600 × 600 (smaller where the source is), about 60 KB each, one
  release asset per book plus `covers.zip`. Each is cut from a public-domain illustration, binding
  or title page; `cover.credit`, `cover.artist`, `cover.year`, `cover.license` and
  `cover.source_page` say which;
- **`genre`** (six shelves, listed in the top-level `genres`), **`summary`** (two or three
  sentences, written for this catalogue, no endings given away), **`author_info`** (name, years of
  birth and death) and, where there is one, **`translator`** (name, years, year of the translation).

`tools/build_shelf.py` builds the covers and the catalogue from `tools/shelf.json` and refuses to
write anything if one cover fails its licence check: the file must be Public domain or CC0 on
Wikimedia Commons, and its artist must have died at least 71 years ago (an anonymous work: published
at least 71 years ago). *The Great Gatsby* therefore does not use its famous 1925 jacket — its artist
died in 1981, so the jacket is public domain in the US but not in the EU.

## Benchmark

Speaker attribution against [PDNC](https://github.com/Priya22/project-dialogism-novel-corpus)
(Vishnubhotla, Hammond & Hirst, LREC 2022) — human-annotated quotations in full-length novels.
Seven of their novels are in this corpus.

| Book | Quotations | Found | Agreement `books-v1` | **Agreement `books-v2`** |
|---|---:|---:|---:|---:|
| The Awakening | 548 | 78.6% | 97.7% | **97.7%** |
| Emma | 1550 | 84.6% | 97.5% | **97.5%** |
| Pride and Prejudice | 1249 | 89.4% | 97.4% | **97.4%** |
| The Sign of the Four | 592 | 81.6% | 97.3% | **97.3%** |
| The Picture of Dorian Gray | 1117 | 74.7% | 96.9% | **96.9%** |
| The Age of Innocence | 1271 | 83.9% | 96.5% | **96.9%** |
| Oliver Twist | 2323 | 76.2% | 91.6% | **92.9%** |
| **total** | **8650** | **81.1%** | 95.8% | **96.2%** |

Two of the seven were revised in `books-v2` (*Oliver Twist*, *The Age of Innocence*); the other
five are byte-identical to `books-v1`, and their agreement is unchanged, as it should be. "Found"
does not move at all — it depends on the edition text, not on the annotation.

### Four caveats, without which the number is dishonest

1. **"Found" is 81%, not 100%.** Editions differ; 19% of PDNC quotations do not appear verbatim
   in our text. That is a limit of the measurement, not an error — but we say it, rather than
   leaving it to a reviewer.
2. **We have not checked whether those 19% are random.** If the missing ones are systematically
   the hard cases (short, split by a narrative tag), the number is optimistic. Unmeasured.
3. **The sample leans easy.** Three of seven books are Austen and Wharton — drawing rooms with
   an explicit "said he". The hardest book, *Oliver Twist*, still scores lowest at 92.9%.
4. **The v2 revision was made by one editor.** The `books-v1` numbers came from a single
   annotation model with no cross-model comparison; the v2 gain came from one person reading
   candidate paragraphs and accepting or rejecting them. Neither limitation is removed by the
   other.

**How the `books-v1` number moved from 91.2% to 95.8%** — by fixing the comparison, not the markup: PDNC's
`quoteText` concatenates fragments split by a narrative tag (searching by the longest fragment
raised coverage from 43.7% to 76.2%); diacritics ("Léonce" vs "Leonce") cost 74 false
mismatches; the two sides pick different main names for the same person, so alias **sets** must
be compared, not their representatives. One typo in the human annotation ("May Wellend") caused
115 further false mismatches.

Reproduce:

```bash
python3 bench/bench_pdnc.py --fetch      # downloads PDNC data from its authors
python3 bench/bench_pdnc.py --all
```

PDNC data is **not** redistributed here — its repository states no licence. `bench/results.json`
holds our numbers so a foreign run has something to compare against.

---

## Verify a package

```bash
python3 tools/check_package.py Dracula.sayfable
```

It **refuses**, it does not warn: offsets must match the text, episodes must reference existing
paragraphs, every speaker must exist in the cast, every chapter in the manifest must have both
its text and its markup, provenance must not be empty, and the addressing fingerprint must match
the text. Until an independent check exists, a format is not a format — it is one application's
save file.

---

## Versioning

The release tag versions the **corpus**, not the format and not a single book. `books-v2` ships
`format_version: 1` — the same format as `books-v1`; nothing in the file layout changed between
them. Fixing the markup of one book produces a new tag **with all books re-issued**: the whole
corpus is 10.6 MB, and a single consistent set is worth more than per-book version lines nobody
can align.

Inside a package, `provenance.json` carries `enrichment_version` — how many times *that book*
has been revised — and a `corrections` list with the date, method and counts of each revision.
So there are three independent numbers, and they mean different things:

| | what it versions | value in this release |
|---|---|---|
| `format_version` | the file layout | `1` (unchanged since `books-v1`) |
| release tag | the corpus as a set | `books-v2` (packages), `books-v3` (catalogue and covers) |
| `enrichment_version` | one book's markup | `2`–`5`, per book |

`catalog.json` ships beside the assets and is generated from the packages themselves and, since
`books-v3`, from `tools/shelf.json` for genre, summary, years and cover — never written by hand. A
release that changes only the catalogue (as `books-v3` does) leaves the packages where they were. It carries `sha256` and `bytes` for every asset, so a downloader can verify and
show the size before fetching.

---

## Citation

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.21963126.svg)](https://doi.org/10.5281/zenodo.21963126)

The corpus is archived on Zenodo. If you use it, please cite:

> Emkuzhev, E. (2026). *SayFable Books: 31 annotated novels in the .sayfable format*
> (version books-v2) [Data set]. Zenodo. https://doi.org/10.5281/zenodo.21963126

The DOI above always resolves to the latest version. To cite this specific release, use the
version DOI [10.5281/zenodo.22160196](https://doi.org/10.5281/zenodo.22160196).
The `books-v1` release remains citable at
[10.5281/zenodo.21963127](https://doi.org/10.5281/zenodo.21963127).

Attribution is a condition of the CC BY 4.0 licence on the markup layer, not a request.

The benchmark compares against the Project Dialogism Novel Corpus (Vishnubhotla, Hammond &
Hirst, LREC 2022), which is **not** redistributed here — `bench/bench_pdnc.py --fetch`
downloads it from the authors.

---

## Licences — three layers

| what | licence | why |
|---|---|---|
| book text (`text/`) | **public domain** | nobody's. The `rights` block gives the years per jurisdiction |
| markup (`markup/`, `characters.json`, `provenance.json`, `manifest.json`) | **CC BY 4.0** | our work. Attribution is a condition, not a request |
| covers (`covers/`) | **public domain** (one CC0) | cut from public-domain works; `cover.license` and `cover.source_page` per book |
| summaries, genres (`tools/shelf.json`, `catalog.json`) | **CC BY 4.0** | our work, like the markup |
| code (`bench/`, `tools/`) | **Apache 2.0** | CC is not meant for software: no patent grant, no warranty disclaimer |

Source texts come from [Project Gutenberg](https://www.gutenberg.org); each package records its
`gutenberg_id`, URL and the sha256 of the file that was downloaded.
