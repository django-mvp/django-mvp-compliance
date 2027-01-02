# FS-005 research

Built from:

- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/014-comparing-versions/research.md (the opening; "Planning notes": N2, which FS-008 and FS-009 also carry, and N3, which FS-010 also carries, N1 being FS-009's; "The comparison", "Addresses" and "Documentation"; "The sketch" and "What already exists", which FS-008, FS-009 and FS-010 also carry where they name their pages; "Reconciling with #132" is in FS-008)

Each section below keeps its own numbers. A D-number, and an FR-, SC- or US-number, belongs to 014 (comparing two versions of a document), the old specification every section here comes from, now FS-005 apart from the offers on the agree page (FS-008), in the account area (FS-009) and on the staff page (FS-010), and replacing the comparison's template (FS-014). N1 to N3 name the maintainer's notes on the prototype, kept in [planning-notes.md](planning-notes.md) where they bear on this specification. Where the text names an old specification in its "FS-0NN" form and means a subject the package has now, it carries the new number of the specification that holds that subject; where it means the old specification itself, the prefix is dropped. An R-number ("R6") is an item of `docs/ROADMAP.md`. An "Article" is an article of `CONSTITUTION.md`. A file the text names beside it (`spec.md`, `plan.md`, `tasks.md`, `sketch.md`) belonged to the old specification's own folder. Issue and pull request numbers are this repository's: #133 is the issue 014 was written for, #132 the issue for the summary of what changed, and #42 the issue for the email about a new version (FS-006). File and line references point at the code as it stood when each section was written.

## How this research was done

From 014.

Written against main at 129adef, which carries the summaries of what changed (#132), and the
approved sketch.

## What the maintainer asked for on the prototype

From 014.

### N2 — "Keep stuff like this generic. 'See what's changed' is perfectly adequate."

**Adopted.** Every link that opens a comparison uses that one string, with no version number. The
comparison names both versions itself (FR-007), so nothing is lost. Recorded as D12.

### N3 — No comparison on the staff page, and "version <version>" links to the version in the admin

**Adopted, with one condition.** The staff page offers no comparison. Each acceptance's version
text links to that version's admin change page. The page is open to anyone holding
`produce_disclosure` alone (ADR 0011), and such a person usually cannot view versions in the admin.
A link that answers "403" is a defect, so the link is drawn only when the person reading may view
versions (`mvp_compliance.view_version`), and the text stays plain otherwise. Showing the whole
document there is a separate issue and is not touched.

## What the sketch settled, and what the build changed

From 014.

### The sketch

#### What the screens need from the code

| Need | How it is met |
|---|---|
| A word-by-word comparison of two stored HTML texts, keeping structure, keeping a removed paragraph or list item whole, well under a second for 15,000 words | `Comparison` in `mvp_compliance/comparison.py`, built on `difflib.SequenceMatcher`, in two passes (below) |
| Both versions with their dates in force, the document's versions for the pickers | One query: `document.versions.published().with_replaced_at()`, already used by the document's page |
| The version in force on a document's page, for the replaced-version alert | Already in that query's result: the version with no `replaced_at`. No extra query |
| The newest version a person accepted, on the account area's list | Already loaded: the acceptances are ordered newest first per document (`of_agreed_documents`) |
| The same on the page asking to agree, in one query for the page | A query over the person's acceptances of the listed documents, ordered newest first, kept in `get_entries` beside #132's query |
| On the staff page, each acceptance's version | `AcceptanceEntry` gains `version_id`. `produce()` already loads the version, so no query is added |

#### What the sketch faked, and what becomes of it

| Faked | Becomes |
|---|---|
| The comparison has no tests and its thresholds were tuned by eye | Tests per FR-002 to FR-006 and FR-009, with the thresholds named as class attributes |
| The staff page's link is added by wrapping entries, with an extra query | `AcceptanceEntry.version_id`, and the template reverses the admin address. `with_version_links` is deleted |
| The agree page reads earlier acceptances in `get_context_data` | Moved into `get_entries`, so the entries carry it like `changes` |
| The stylesheet is linked from the comparison page only | Kept: the marks occur nowhere else |
| New strings are not in the catalogue | Added to `locale/en/LC_MESSAGES/django.po`, and the page-strings test lists the new template |
| A bare `compare/` address compares the version in force with the one before it | Removed. FR-009 asks for an address built from the two versions, and nothing links to a bare one. Both numbers are required, and either missing answers "not found" |

## The comparison

From 014.

**Two passes.** A single `SequenceMatcher` over every token of two 15,000-word texts did not finish
in two minutes in the sketch: its cost grows with the product of the lengths. The sketch's two
passes answer in about 0.2 seconds:

1. Each text is split into its top-level elements (a heading, a paragraph, a list item; a list is
   opened into its items). The elements are compared as whole strings, whitespace collapsed. Equal
   runs are copied from the newer version.
2. Within a range that differs, each newer element is paired with the first older element at least
   half alike by its words, and those two are compared word by word. An element with no partner is
   added or removed whole, with its own markup.

**Pathological input.** Two entirely different texts give one range that differs, and pairing
then compares every element with every other. Cheap upper bounds on the ratio do not help: the
design review measured 7.7 seconds on two 15,000-word texts of 15-word list items that share
nothing. Each newer element is therefore tried only against the next `window` (8) unpaired older
elements, which bounds the pass at elements × 8. A paragraph moved further than that shows as
removed in one place and added in the other, which is what D5 already says of a moved paragraph.
The test for SC-004 counts the pairing comparisons, which is deterministic, as well as timing two
texts that share nothing and two that differ throughout.

**Tokens.** Tags are matched quote-aware, `<(?:[^>"']|"[^"]*"|'[^']*')*>`. The installed nh3
(0.3.7) escapes `<` and `>` in attribute values, but `pyproject.toml` allows nh3 0.2, whose output
the review could not check, and a project can supply its own renderer.

**Output safety (FR-006, Article V).** The output is made only of tokens taken from the two stored
texts, which passed the sanitiser at publication, plus `<ins>`, `<del>` and a hidden `<span>`
holding a translated label that is escaped. The sanitiser's allow list contains neither `ins` nor
`del`, so a mark can never be confused with stored content. A removed word's tags are dropped and
an added word's tags kept outside the mark, so no mark ever spans a tag boundary and every element
stays balanced. The tests assert that the output, with the marks removed, holds no tag that is not
in one of the two inputs.

**Words.** A word is a run of non-space characters with its punctuation, as the sketch has it.
Character-level marks were ruled out (D5). Whitespace between two changed words is folded into the
change, so a rewritten phrase is one removal and one addition.

## Addresses

From 014.

`<slug>/compare/?from=<number>&to=<number>`, named `mvp_compliance:comparison`. It is nested under
the document's slug, so no document slug can collide with it, and FR-021's reserved-slug clause is
met by the route's shape. The order of the two numbers does not matter (FR-008).

## Documentation

From 014.

`docs/pages.md` gains a section on comparing versions: what it shows, where the package offers
it, its address, how to link to it and its template. The README's list of pages and the CHANGELOG
are updated. The specs that describe the pages gaining a link are updated to read as current:
004 (the version link), 006, 008 and 009.

## What already exists

From 014.

```
word-by-word comparison            · 4, standard library · difflib.SequenceMatcher
HTML tokenising                    · 7, new · searched mvp_compliance/, nh3 (only sanitises), markdown (only renders), django.utils.html (escapes only); a regular expression over sanitised HTML is enough
escaping the hidden label          · 4, Django · django.utils.html.escape
the comparison page's shell        · 2, this repo · DocumentView's template, its side list and actions slot
version pickers                    · 3, package · c-mvp.dropdown, as the version switcher uses it
the version card                   · 3, package · c-mvp.card and daisyUI's list, as the agree page uses them
"nothing to mark" alert            · 3, package · c-alert
the marks' look                    · 7, new · the prebuilt stylesheet has no rule for ins or del and no colour-with-opacity utility (checked in mvp/static/css/django-mvp.css); a nine-line stylesheet using the theme's colours
versions with dates in force       · 2, this repo · VersionQuerySet.published().with_replaced_at()
newest accepted version, account   · 2, this repo · AgreedDocumentsView.get_entries, already ordered newest first
newest accepted version, agree     · 2, this repo · Acceptance.objects.for_person
admin address of a version         · 4, Django · the admin's named URL admin:mvp_compliance_version_change
permission to view a version       · 4, Django · {{ perms.mvp_compliance.view_version }}
```
