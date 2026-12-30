# sayfable-books

**100 public-domain books, marked up for reading aloud** in the
[SayFable](https://testflight.apple.com/join/XGvKd4Xs) app for iPhone: scenes, speakers, cast, narrators, places
and moods. *A Christmas Carol* comes in English and in 30 translations; 22 books come in their original language
with an English translation beside it, two novels by Mark Twain and *The Arabian Nights* with a Russian one, and *The Jungle Book*
with four old translations: French, Polish, Swedish and Russian.

```
Books  100   ·   226,219 paragraphs   ·   25,472 scenes   ·   14,659 characters
             208,364 speech spans   ·   100.3 MB for the whole set
```

**Two lines of releases, and they are not the same thing:**

| | `books-v10` (current) | `books-v1` – `books-v3` |
|---|---|---|
| books | 100 | 31 |
| format | `.sayfable` v2: `manifest.json` and the cover are open, text and markup are **sealed for the app** | `.sayfable` v1: open, described below |
| for | readers of the SayFable app | anyone: research, other readers, reuse under CC BY 4.0 |

The open packages stay where they were, in the `books-v2` release and on Zenodo. Nothing was withdrawn.

Speaker attribution measured against human annotation
([PDNC](https://github.com/Priya22/project-dialogism-novel-corpus), LREC 2022):
**98.1% agreement on the 6,746 quotations found** in seven books (`books-v2`: 96.2% on 7,013).
See [Benchmark](https://github.com/kubataba/sayfable-books#benchmark).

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

This describes the open packages of `books-v1` – `books-v3`. A v2 package keeps `manifest.json` with the same fields
and `format_version: 2`; its other files are sealed.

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
| Adventures of Huckleberry Finn (English and Russian) | Mark Twain | 1884 | 76 | 43 | 2183 | 262 | 123 | 1618 | 1.34 MB | US+EU+UK |
| The Adventures of Pinocchio (Italian and English) | Carlo Collodi | 1883 | 16865 | 36 | 1754 | 160 | 101 | 1321 | 0.71 MB | US+EU+UK |
| The Adventures of Sherlock Holmes | Arthur Conan Doyle | 1892 | 1661 | 12 | 2527 | 213 | 125 | 3736 | 0.81 MB | US+EU+UK |
| The Adventures of Tom Sawyer (English and Russian) | Mark Twain | 1876 | 74 | 37 | 1865 | 217 | 78 | 1374 | 0.96 MB | US+EU+UK |
| The Age of Innocence | Edith Wharton | 1920 | 541 | 34 | 2071 | 178 | 99 | 1724 | 0.64 MB | US+EU+UK |
| Aesop’s Fables | Aesop, translated by George Fyler Townsend | 1867 | 21 | 21 | 815 | 313 | 456 | 456 | 0.58 MB | US+EU+UK |
| Alice’s Adventures in Wonderland | Lewis Carroll | 1865 | 11 | 12 | 789 | 77 | 56 | 1114 | 0.30 MB | US+EU+UK |
| Andersen’s Fairy Tales | Hans Christian Andersen | 1835 | 1597 | 18 | 956 | 165 | 253 | 1023 | 0.45 MB | US+EU+UK |
| Anna Karenina (Russian and English) | Leo Tolstoy | 1877 | 1399 | 239 | 7597 | 731 | 381 | 6213 | 4.11 MB | US+EU+UK, Spain from 2027 |
| The Arabian Nights (English and Russian) | Andrew Lang, Kate Douglas Wiggin, Nora A. Smith | 1909 | 128, 20916, 5668 | 39 | 2279 | 532 | 485 | 2419 | 1.73 MB | US+EU+UK |
| Around the World in Eighty Days (French and English) | Jules Verne | 1872 | 103 | 37 | 1977 | 213 | 104 | 1240 | 0.94 MB | US+EU+UK |
| The Awakening, and Selected Short Stories | Kate Chopin | 1899 | 160 | 51 | 1356 | 187 | 119 | 900 | 0.47 MB | US+EU+UK |
| The Blue Castle | L. M. Montgomery | 1926 | 67979 | 45 | 1523 | 190 | 65 | 1415 | 0.62 MB | US+EU+UK |
| Candide, or Optimism (French and English) | Voltaire | 1759 | 19942 | 30 | 246 | 144 | 112 | 688 | 0.61 MB | US+EU+UK |
| Carmen | Prosper Mérimée | 1845 | 2465 | 4 | 391 | 58 | 54 | 785 | 0.22 MB | US+EU+UK |
| A Christmas Carol | Charles Dickens | 1843 | 46 | 6 | 711 | 48 | 68 | 658 | 4.36 MB | US+EU+UK |
| Cossack Fairy Tales and Folk Tales | R. Nisbet Bain | 1894 | 29672 | 28 | 442 | 256 | 348 | 1548 | 0.48 MB | US+EU+UK |
| The Count of Monte Cristo (French and English) | Alexandre Dumas | 1846 | 1184 | 117 | 18347 | 821 | 309 | 16741 | 5.24 MB | US+EU+UK |
| Crime and Punishment | Fyodor Dostoevsky | 1866 | 2554 | 42 | 3915 | 229 | 144 | 4017 | 1.18 MB | US+EU+UK, Spain from 2027 |
| Heart (Cuore) (Italian and English) | Edmondo De Amicis | 1886 | 28961 | 101 | 954 | 209 | 262 | 1254 | 1.27 MB | US+EU+UK |
| Czechoslovak Fairy Tales | Parker Fillmore | 1919 | 32217 | 16 | 1305 | 220 | 194 | 844 | 0.40 MB | US+EU+UK |
| Don Quixote (Spanish and English) | Miguel de Cervantes | 1605 | 996 | 130 | 5021 | 707 | 340 | 5046 | 3.90 MB | US+EU+UK |
| Dracula | Bram Stoker | 1897 | 345 | 27 | 2093 | 282 | 100 | 1863 | 0.82 MB | US+EU+UK |
| Emily Brontë | A. Mary F. Robinson | 1883 | 25789 | 20 | 643 | 186 | 79 | 600 | 0.43 MB | US+EU+UK |
| Emma | Jane Austen | 1815 | 158 | 55 | 2318 | 262 | 52 | 2265 | 0.96 MB | US+EU+UK |
| Ethan Frome | Edith Wharton | 1911 | 4517 | 10 | 737 | 71 | 29 | 555 | 0.24 MB | US+EU+UK |
| The Extraordinary Adventures of Arsène Lupin, Gentleman-Burglar (French and English) | Maurice Leblanc | 1907 | 6133 | 9 | 2336 | 135 | 87 | 1582 | 0.75 MB | US+EU+UK |
| Flatland: A Romance of Many Dimensions | Edwin A. Abbott | 1884 | 201 | 23 | 422 | 115 | 40 | 428 | 0.31 MB | US+EU+UK |
| Frankenstein | Mary Shelley | 1818 | 84 | 28 | 764 | 190 | 84 | 1061 | 0.57 MB | US+EU+UK |
| Georgian Folk Tales | Marjory Wardrop | 1894 | 44536 | 40 | 681 | 316 | 443 | 801 | 0.46 MB | US+EU+UK |
| Great Expectations | Charles Dickens | 1861 | 1400 | 59 | 3834 | 326 | 125 | 3964 | 1.07 MB | US+EU+UK |
| The Great Gatsby | F. Scott Fitzgerald | 1925 | 64317 | 9 | 1635 | 111 | 83 | 1410 | 0.36 MB | US+EU+UK |
| The Green Mummy | Fergus Hume | 1908 | 2868 | 27 | 2469 | 163 | 37 | 2918 | 0.66 MB | US+EU+UK |
| Gulliver’s Travels | Jonathan Swift | 1726 | 829 | 41 | 642 | 252 | 144 | 439 | 0.69 MB | US+EU+UK |
| Heart of Darkness | Joseph Conrad | 1899 | 219 | 3 | 201 | 63 | 50 | 1395 | 0.29 MB | US+EU+UK |
| The Home and the World | Rabindranath Tagore | 1916 | 7166 | 23 | 1435 | 156 | 59 | 1243 | 0.48 MB | US+EU+UK |
| A Honeymoon in Space | George Griffith | 1901 | 19476 | 22 | 1128 | 147 | 57 | 1004 | 0.41 MB | US+EU+UK |
| Household Tales by Brothers Grimm | Jacob and Wilhelm Grimm | 1812 | 5314 | 210 | 2185 | 1311 | 1513 | 6030 | 2.05 MB | US+EU+UK |
| Hunger (Norwegian and English) | Knut Hamsun | 1890 | 8387 | 4 | 1287 | 133 | 98 | 798 | 0.61 MB | US+EU+UK, Spain from 2033 |
| The Interesting Narrative of the Life of Olaudah Equiano | Olaudah Equiano | 1789 | 15399 | 13 | 324 | 146 | 139 | 145 | 0.45 MB | US+EU+UK |
| Jane Eyre | Charlotte Brontë | 1847 | 1260 | 39 | 4074 | 317 | 110 | 3824 | 1.16 MB | US+EU+UK |
| A Journey to the Centre of the Earth (French and English) | Jules Verne | 1864 | 3748 | 45 | 2267 | 232 | 54 | 1334 | 0.97 MB | US+EU+UK |
| The Jungle Book (English, French, Polish, Russian, Swedish) | Rudyard Kipling | 1894 | 236 | 14 | 939 | 111 | 111 | 1178 | 1.38 MB | US+EU+UK |
| King Arthur and the Knights of the Round Table | Thomas Malory, Rupert S. Holland | 1919 | 36462 | 15 | 1685 | 359 | 351 | 2050 | 0.71 MB | US+EU+UK, Spain from 2033 |
| The King in Yellow | Robert W. Chambers | 1895 | 8492 | 11 | 1916 | 159 | 188 | 1719 | 0.54 MB | US+EU+UK |
| The Late Tenant | Louis Tracy (as Gordon Holmes); possible co-author M. P. Shiel | 1906 | 35691 | 22 | 1672 | 152 | 57 | 1630 | 0.48 MB | US+EU+UK, Spain from 2028 |
| The Life and Adventures of Robinson Crusoe | Daniel Defoe | 1719 | 521 | 20 | 730 | 203 | 71 | 315 | 0.58 MB | US+EU+UK |
| Les Misérables (French and English) | Victor Hugo | 1862 | 135 | 365 | 12849 | 1452 | 627 | 6243 | 6.10 MB | US+EU+UK |
| Life on the Mississippi | Mark Twain | 1883 | 245 | 65 | 1907 | 356 | 267 | 1258 | 0.92 MB | US+EU+UK |
| Little Women | Louisa May Alcott | 1868 | 37106 | 48 | 3925 | 353 | 163 | 3704 | 1.27 MB | US+EU+UK |
| Lorna Doone: A Romance of Exmoor | R. D. Blackmore | 1869 | 17460 | 77 | 3317 | 463 | 185 | 2811 | 1.45 MB | US+EU+UK |
| The Love Letters of Mary Wollstonecraft to Gilbert Imlay | Mary Wollstonecraft | 1798 | 34413 | 77 | 518 | 133 | 24 | 701 | 0.38 MB | US+EU+UK |
| Madame Bovary (French and English) | Gustave Flaubert | 1857 | 2413 | 35 | 2995 | 296 | 105 | 1647 | 1.31 MB | US+EU+UK |
| The Man Who Was Thursday | G. K. Chesterton | 1908 | 1695 | 16 | 1254 | 96 | 61 | 1328 | 0.39 MB | US+EU+UK |
| Max Havelaar (Dutch and English) | Multatuli | 1860 | 70128 | 21 | 1765 | 170 | 90 | 838 | 0.94 MB | US+EU+UK |
| The Merry Adventures of Robin Hood | Howard Pyle | 1883 | 964 | 23 | 1684 | 194 | 129 | 2286 | 0.70 MB | US+EU+UK |
| Middlemarch | George Eliot | 1871 | 145 | 88 | 4676 | 464 | 166 | 4732 | 1.75 MB | US+EU+UK |
| Moby Dick; Or, The Whale | Herman Melville | 1851 | 2701 | 137 | 2521 | 474 | 178 | 2211 | 1.29 MB | US+EU+UK |
| The Monk | M. G. Lewis | 1796 | 601 | 13 | 1830 | 244 | 102 | 1762 | 0.80 MB | US+EU+UK |
| Moods | Louisa May Alcott | 1864 | 28203 | 21 | 1575 | 145 | 57 | 1123 | 0.62 MB | US+EU+UK |
| Mrs. Dalloway | Virginia Woolf | 1925 | 71865 | 6 | 758 | 110 | 99 | 431 | 0.27 MB | US+EU+UK |
| The Mysteries of Udolpho | Ann Radcliffe | 1794 | 3268 | 57 | 3352 | 461 | 166 | 3369 | 1.48 MB | US+EU+UK |
| The Mystery of Edwin Drood | Charles Dickens | 1870 | 564 | 23 | 2444 | 166 | 66 | 2468 | 0.81 MB | US+EU+UK |
| The Narrative of Arthur Gordon Pym of Nantucket | Edgar Allan Poe | 1838 | 51060 | 26 | 342 | 155 | 57 | 63 | 0.44 MB | US+EU+UK |
| The Hunchback of Notre-Dame (French and English) | Victor Hugo | 1831 | 2610 | 61 | 3794 | 325 | 185 | 3119 | 1.84 MB | US+EU+UK |
| Oliver Twist | Charles Dickens | 1838 | 730 | 53 | 3834 | 292 | 156 | 4248 | 1.02 MB | US+EU+UK |
| Peter Pan | J. M. Barrie | 1911 | 16 | 17 | 1654 | 138 | 47 | 1441 | 0.52 MB | US+EU |
| The Phantom of the Opera (French and English) | Gaston Leroux | 1910 | 175 | 29 | 2746 | 203 | 88 | 1785 | 1.08 MB | US+EU+UK |
| The Picture of Dorian Gray | Oscar Wilde | 1890 | 174 | 21 | 1500 | 154 | 59 | 1514 | 0.53 MB | US+EU+UK |
| The Pirate | Walter Scott | 1822 | 42389 | 43 | 2513 | 277 | 101 | 3106 | 1.16 MB | US+EU+UK |
| A Portrait of the Artist as a Young Man | James Joyce | 1916 | 4217 | 5 | 2085 | 170 | 131 | 2454 | 0.47 MB | US+EU+UK |
| Pride and Prejudice | Jane Austen | 1813 | 1342 | 61 | 2053 | 300 | 48 | 2045 | 0.86 MB | US+EU+UK |
| Quo Vadis (Polish and English) | Henryk Sienkiewicz | 1896 | 2853 | 75 | 4259 | 440 | 195 | 2822 | 2.19 MB | US+EU+UK |
| The Red Badge of Courage | Stephen Crane | 1895 | 73 | 24 | 969 | 106 | 69 | 500 | 0.30 MB | US+EU+UK |
| The Romance of Tristan and Iseult (French and English) | Joseph Bédier | 1900 | 14244 | 19 | 969 | 179 | 97 | 526 | 0.64 MB | US+EU+UK, Spain from 2034 |
| Romeo and Juliet | William Shakespeare | 1597 | 1513 | 26 | 1084 | 98 | 42 | 2021 | 0.37 MB | US+EU+UK |
| Roumanian Fairy Tales | Mite Kremnitz | 1882 | 20552 | 19 | 1408 | 269 | 272 | 1006 | 0.51 MB | US+EU+UK |
| The Scarlet Letter | Nathaniel Hawthorne | 1850 | 25344 | 25 | 754 | 137 | 57 | 682 | 0.46 MB | US+EU+UK |
| The Secret Garden | Frances Hodgson Burnett | 1911 | 113 | 27 | 2132 | 174 | 48 | 2220 | 0.61 MB | US+EU+UK |
| Sense and Sensibility | Jane Austen | 1811 | 161 | 50 | 1809 | 250 | 46 | 1571 | 0.81 MB | US+EU+UK |
| The Shunned House | H. P. Lovecraft | 1937 | 31469 | 5 | 74 | 33 | 28 | 1 | 0.16 MB | US+EU+UK |
| The Sign of the Four | Arthur Conan Doyle | 1890 | 2097 | 12 | 773 | 111 | 48 | 1273 | 0.36 MB | US+EU+UK |
| Silas Marner | George Eliot | 1861 | 550 | 22 | 819 | 128 | 57 | 893 | 0.46 MB | US+EU+UK |
| The Slaves of the Padishah | Mór Jókai | 1853 | 39048 | 33 | 2828 | 254 | 183 | 1762 | 0.81 MB | US+EU+UK |
| The Song of the Blood-Red Flower (Finnish and English) | Johannes Linnankoski | 1905 | 12935 | 33 | 2802 | 158 | 119 | 2181 | 0.96 MB | US+EU+UK |
| The Sorrows of Young Werther | Johann Wolfgang von Goethe | 1774 | 2527 | 4 | 437 | 111 | 55 | 639 | 0.30 MB | US+EU+UK |
| The Strange Case of Dr. Jekyll and Mr. Hyde | Robert Louis Stevenson | 1886 | 43 | 10 | 339 | 70 | 29 | 442 | 0.21 MB | US+EU+UK |
| Tess of the d’Urbervilles | Thomas Hardy | 1891 | 110 | 60 | 3237 | 301 | 120 | 2367 | 0.92 MB | US+EU+UK |
| The Three Musketeers (French and English) | Alexandre Dumas | 1844 | 1257 | 69 | 8691 | 500 | 193 | 7926 | 2.65 MB | US+EU+UK |
| Thuvia, Maid of Mars | Edgar Rice Burroughs | 1920 | 72 | 14 | 1296 | 103 | 51 | 678 | 0.32 MB | US+EU+UK, Spain from 2031 |
| The Time Machine | H. G. Wells | 1895 | 35 | 17 | 308 | 85 | 33 | 1496 | 0.32 MB | US+EU+UK, Spain from 2027 |
| Treasure Island | Robert Louis Stevenson | 1883 | 120 | 35 | 1380 | 188 | 69 | 1203 | 0.48 MB | US+EU+UK |
| The Turn of the Screw | Henry James | 1898 | 209 | 25 | 787 | 95 | 28 | 950 | 0.32 MB | US+EU+UK |
| Twenty Thousand Leagues under the Sea (French and English) | Jules Verne | 1870 | 164 | 47 | 3544 | 343 | 81 | 2424 | 1.65 MB | US+EU+UK |
| Twenty Years After (French and English) | Alexandre Dumas | 1845 | 1259 | 99 | 12323 | 653 | 273 | 11815 | 3.47 MB | US+EU+UK |
| The War of the Worlds | H. G. Wells | 1898 | 36 | 28 | 885 | 164 | 103 | 381 | 0.37 MB | US+EU+UK, Spain from 2027 |
| The Wind in the Willows | Kenneth Grahame | 1908 | 289 | 12 | 917 | 123 | 71 | 1051 | 0.48 MB | US+EU+UK |
| The Wonderful Adventures of Nils (Swedish and English) | Selma Lagerlöf | 1906 | 10935 | 55 | 3008 | 368 | 392 | 2480 | 1.84 MB | US+EU+UK |
| The Wonderful Wizard of Oz | L. Frank Baum | 1900 | 55 | 25 | 1108 | 164 | 65 | 1119 | 0.45 MB | US+EU+UK |
| Wuthering Heights | Emily Brontë | 1847 | 768 | 34 | 1947 | 248 | 41 | 2563 | 0.78 MB | US+EU+UK |

***Peter Pan* is not for the United Kingdom**: there Great Ormond Street Hospital holds a right to royalties from it that has no end. Its `rights` say US+EU.

**8 books are not yet free in Spain**: *Crime and Punishment* (2027), *Hunger* (2033), *King Arthur and the Knights of the Round Table* (2033), *The Late Tenant* (2028), *The Romance of Tristan and Iseult* (2034), *Thuvia, Maid of Mars* (2031), *The Time Machine* (2027), *The War of the Worlds* (2027). The `rights` block is in every package and in
`catalog.json`, so a distributor can decide **before** downloading. Public domain is determined
by US law; outside the US the `rights` fields apply, and the decision is the distributor's.

### Known limits

These were written for `books-v2`; the markup since `books-v4` was made anew.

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

## What changed in `books-v10`

- **Four new books, a hundred in all**: *Peter Pan*, *The Jungle Book*, *Aesop's Fables* and a new *The Arabian Nights*.
- ***The Arabian Nights* is a SayFable edition from three classic versions** and takes the place of Andrew Lang's volume. The base is Lang
  (1898); Gulnare of the Sea, the full Aladdin, the City of Brass, Codadad and Ali Baba come from the collection of Kate Douglas Wiggin and Nora A. Smith (1909),
  the last page from Jonathan Scott (1811). Gulnare and the City of Brass, written in a much older English, are retold in the manner
  of Lang with the help of a language model; each person has one name throughout, and a few words that would hurt a reader today are changed.
  The Russian text beside it is a new translation made by a language model for this edition.
- *The Jungle Book* carries four old translations: French, Polish, Swedish and Russian. Verses the Russian translator left out are ours, in italics.
- **Whose name is whose**: 2,881 by-names in 86 books belonged to somebody else or to nobody (“the captain” of a book with four captains, “his wife”, “the boy”).
  They are gone from the characters, and a name is now carried by the one it means.
- The Russian of *A Christmas Carol*, *Tom Sawyer*, *Huckleberry Finn* and *Anna Karenina*: words with two readings are marked with their stress, the missing “ё” is in its place, misprints are mended.
- Ten French originals: the author's words inside a speech went to the character's voice in 93 places; the narrator reads them.
- *Wuthering Heights*: Nelly Dean tells two chapters that had no teller of their own.
- 87 packages are rebuilt, the other 9 are the same files, byte for byte.

---

## What changed in `books-v9`

- **107 places in 19 two-language books, where the English translation had slipped into the neighbouring paragraph**, stand
  where the original has them: mostly the author's words after a speech (“asked the notary”), which another voice read. Most
  of them are in *The Count of Monte Cristo* and *Don Quixote*.
- *The Wonderful Adventures of Nils*, “Little Mats' Funeral”: the old translation is abridged, and pieces of a dream it tells
  earlier stood inside the funeral. They are gone from there (the dream is told whole in the next chapter), and the sentences
  of the original they had pushed out are translated by a language model and marked.
- **137 replies in 19 two-language books that the narrator read are given to the people who say them**: mostly the opening words of a
  reply (“Ah, traitor!” said Petronius) that the translation puts before the author's words and the original after them.
- **The cast lists real people.** A reply said by two or three together stood under a double name (“Tom Sawyer and Huckleberry Finn”)
  with a voice of its own; it is now the main speaker's. Three dialogues where two people shared one name are dealt out, and people
  listed under several names (Sindbad, Haroun-al-Raschid, Jo March) are one. 52 books, 151 fewer entries in the casts.
- *Heart (Cuore)* and *The Hunchback of Notre-Dame* carry their English titles; the original title, and the author's name in
  the letters of the original, stand beside them in the catalogue.
- The Russian text of the two novels by Mark Twain: words the scan had broken in two (“разбой ников”) and misprints are mended,
  and three places cut at the wrong paragraph.
- One short reply the old translation of *Twenty Thousand Leagues under the Sea* leaves out was added and is marked as ours;
  otherwise the texts and the scenes are the same. 62 packages are rebuilt, the other 35 are the same files, byte for byte.

---

## What changed in `books-v8`

- **2 new books in two languages**: Victor Hugo's *Les Misérables*, the French original with the English translation by
  Isabel F. Hapgood, and Leo Tolstoy's *Anna Karenina*, the Russian original with the English translation by Constance Garnett.
- **Two novels by Mark Twain have a Russian edition beside the English original**: *The Adventures of Tom Sawyer* and
  *Adventures of Huckleberry Finn*, translated by Mikhail Engelhardt (1861–1915; public domain) and matched to the original by
  paragraph. Passages the old translation leaves out were translated by a language model and are marked.
- **The voices of all books were compared with the words «said X» and, in two-language books, with the original.** 26 published
  books are corrected: a character's line was read by the narrator in the translation, or by another character.
- *A Christmas Carol*: seven places are given to the right speaker, one of them in all 30 translations; the Russian voice
  pronounces more words correctly.
- The other 66 packages are the same files, byte for byte.

---

## What changed in `books-v7`

- **5 new books in two languages**: *The Count of Monte Cristo* and *Twenty Years After* from French, *Don Quixote* from Spanish,
  *Quo Vadis* from Polish, *The Wonderful Adventures of Nils* from Swedish.
- **The 15 two-language books are rebuilt.** Words that the old translation leaves out and that were added from the original
  are marked (`a` of an edition's paragraph, the app shows them in italics); sentences cut in two, lost quotation marks and
  repeated phrases are mended; footnotes of the old editions and leftover marks of italics are out of the text; a scene whose
  time or place is not known says nothing instead of «unknown» in the book's language.
- *A Christmas Carol*: new voices for three characters, six words of the Russian text corrected, and a table of stresses for
  the Russian voice.
- The author or the title is spelled better in six entries of the catalogue; the other 74 packages are the same files, byte for byte.

---

## What changed in `books-v6`

- **15 new books in two languages**: the original with an English translation beside it, paragraph by paragraph. From French
  *The Three Musketeers*, *Notre-Dame de Paris*, *Madame Bovary*, *Candide*, *The Phantom of the Opera*, *Arsène Lupin*,
  *The Romance of Tristan and Iseult* and three novels by Jules Verne; from Italian *Pinocchio* and *Cuore*; from Dutch
  *Max Havelaar*; from Norwegian *Hunger*; from Finnish *The Song of the Blood-Red Flower*.
- The English text is an old public-domain translation, matched to the original by paragraph. Where that translation
  leaves a passage out, the passage was translated by a language model.
- `title` of such a book is its English title, `original_title` the original one; `language` is the original's and
  `editions` lists the other languages in the package.
- The 75 books of `books-v5` are the same files, byte for byte.

---

## What changed in `books-v5`

- **10 new books**: folk and fairy tales of seven traditions (*Household Tales by Brothers Grimm*, all 210 of them;
  *Andersen's Fairy Tales*; Cossack, Czechoslovak, Georgian and Roumanian tales; *The Arabian Nights Entertainments*),
  Goethe's *The Sorrows of Young Werther*, Mór Jókai's *The Slaves of the Padishah* and Rabindranath Tagore's
  *The Home and the World*.
- The 65 books of `books-v4` are the same files, byte for byte.

---

## What changed in `books-v4`

- **34 new books**, and the 31 earlier ones marked anew. *A Christmas Carol* carries 30 translations.
- **The new packages are sealed** (`format_version: 2`): they open in the SayFable app and not elsewhere. The open
  `books-v2` packages remain available.
- **Overlapping shelves** in `catalog.json`: the top-level `shelves` (genres and plot types in one list) and
  `shelves` of every book. `genre` and `genres` stay for apps released before.
- The markup and the translations were made by language models and checked by samples, not line by line.
- `mirrors` is empty for this release: the new packages are not on Zenodo.

`tools/build_catalog.py` builds the release from finished packages and `tools/shelf.json`.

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

**`books-v4`, the same seven books and the same comparison:**

| Book | Found | Agreement |
|---|---:|---:|
| Emma | 83.0% | 99.5% |
| Pride and Prejudice | 83.7% | 99.2% |
| The Picture of Dorian Gray | 74.7% | 98.8% |
| The Awakening | 77.7% | 98.4% |
| The Age of Innocence | 72.4% | 98.3% |
| The Sign of the Four | 81.6% | 96.9% |
| Oliver Twist | 75.3% | 96.3% |
| **total** | **78.0%** | **98.1%** |

Agreement is counted over the quotations found, and fewer were found than in `books-v2` (6,746 against 7,013), so the
two totals are not over exactly the same quotations. The packages are sealed, so this run cannot be repeated from the
release; the `books-v2` run below can.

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
| `format_version` | the file layout | `2`, sealed (`1` in `books-v1` – `books-v3`) |
| release tag | the corpus as a set | `books-v4` (packages, catalogue and covers) |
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
| markup of `books-v1` – `books-v3` (`markup/`, `characters.json`, `provenance.json`, `manifest.json`) | **CC BY 4.0** | our work. Attribution is a condition, not a request |
| markup and translations of `books-v4` | all rights reserved | sealed in the packages, for use in the SayFable app. The book texts themselves stay public domain |
| covers (`covers/`) | **public domain** (some CC0) | cut from public-domain works; `cover.license` and `cover.source_page` per book |
| summaries, genres (`tools/shelf.json`, `catalog.json`) | **CC BY 4.0** | our work, like the markup |
| code (`bench/`, `tools/`) | **Apache 2.0** | CC is not meant for software: no patent grant, no warranty disclaimer |

Source texts come from [Project Gutenberg](https://www.gutenberg.org); each package records its
`gutenberg_id`, URL and the sha256 of the file that was downloaded.
