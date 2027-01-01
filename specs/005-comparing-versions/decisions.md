# FS-005 decisions

Built from:

- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/014-comparing-versions/decisions.md (the opening and D1 to D5, D7 to D12, D14 and D16 to D18; D2 is carried by FS-008 too, D7 by FS-008, FS-009 and FS-010, and D10 and D12 by FS-008 and FS-009; D6 is in FS-008 and FS-009, D13 and D15 in FS-010)
- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/014-comparing-versions/spec.md (its Clarifications: session 2026-10-26, every question and answer except which accepted version is compared, which is in FS-008 and FS-009; session 2026-10-27, both, the first also in FS-010 and the second also in FS-008 and FS-009)

Each section below keeps its own numbers. A D-number, and an FR-, SC- or US-number, belongs to 014 (comparing two versions of a document), the old specification every section here comes from, now FS-005 apart from the offers on the agree page (FS-008), in the account area (FS-009) and on the staff page (FS-010), and replacing the comparison's template (FS-014). N1 to N3 name the maintainer's notes on the prototype, kept in [planning-notes.md](planning-notes.md) where they bear on this specification. Where the text names an old specification in its "FS-0NN" form and means a subject the package has now, it carries the new number of the specification that holds that subject; where it means the old specification itself, the prefix is dropped. An R-number ("R6") is an item of `docs/ROADMAP.md`. An "Article" is an article of `CONSTITUTION.md`. A file the text names beside it (`spec.md`, `plan.md`, `tasks.md`, `sketch.md`) belonged to the old specification's own folder. Issue and pull request numbers are this repository's: #133 is the issue 014 was written for, #132 the issue for the summary of what changed, and #42 the issue for the email about a new version (FS-006). File and line references point at the code as it stood when each section was written.

## How these decisions were taken

From 014.

Rationale too long to sit inside `spec.md`, and the record of every ambiguity resolved without
escalating it. The feature request (#133) was read and specified without a round of questions, so
each place it was silent was filled with a reading and is listed here. Each entry names what was
unclear, what was chosen, and why the choice is defensible. Any of them can be overruled in review
of the specification.

## A feature of its own

From 014.

### D1 — It is a feature, and one of its own

**Ambiguous**: comparing versions sits next to the document pages (FS-004), and one new way inside
an existing feature would be added to that feature's spec instead.

**Chosen**: a new specification. After it, a reader can compare two versions, a person can see
everything that changed since they last agreed, and staff can see how an old acceptance differs
from what is in force. Those are several new ways, on four existing pages, for three different
people, and no existing spec describes any of them.

**Why defensible**: the roadmap item (R6) was widened on 2026-10-26 to name the comparison as its
own part, and the request names all three readers.

**ADR:** none — a ruling on how this work was run, not on the code

### D2 — The summary of what changed is a sibling, and nothing here depends on it

**Ambiguous**: the request opens by contrasting itself with the summary, and both serve R6.

**Chosen**: the summary written by whoever prepares a version is #132, built separately. This
feature does not show it, place itself beside it, or assume it exists.

**Why defensible**: the two answer different questions (what the editor chose to say, and exactly
what changed) and can ship in either order. Coupling them would make whichever is built second
reopen the first.

**Revisit if**: both are in place and the page asking to agree needs one arrangement for the two.
That is a question for the later of the two to settle on its prototype.

**ADR:** none — a scope boundary between two pieces of work; nothing in the code depends on it

### D10 — The specs of the pages that gain an offer are edited when this is built

**Ambiguous**: 008 says its list "offers no way to accept" a newer version, and 009 says a
summary of what changed "is R6". Neither mentions comparisons.

**Chosen**: this spec states what each of those pages offers. When the feature is built, the scope
lines of 004, 006, 008 and 009 that describe what their pages show are brought up to
date in the same pull request, so each still reads as current. #132 is editing 002 and 009 at
the same time, and the later of the two to merge reconciles 009.

**ADR:** none — a documentation task carried out in this pull request

### D11 — A sketch comes first

**Chosen**: a sketch is shown and approved before anything is planned. How marked-up text reads, how a reader chooses the version to
compare with, and how the offer sits on four existing pages are judgements a test cannot settle.

**ADR:** none — a ruling on how this work was run

## What is compared

From 014.

### Clarifications, session 2026-10-26

- **Q**: Are drafts ever compared, for instance a draft against the version in force while it is
  being written? → **A**: No (FR-011). A draft is visible only to the people who manage documents,
  and every page this feature touches is read by people who must never see one. Comparing a draft
  in the admin preview is a separate need of the person writing it and is not this feature.
- **Q**: Which text is compared, the Markdown or the HTML? → **A**: The HTML stored at publication
  (FR-005). It is what a reader was served and what an acceptance is evidence of. Markdown is never
  rendered at request time.

### D3 — Only published versions are compared, and drafts never

**Ambiguous**: the request says "any two published versions", which leaves out drafts, but a person
writing a new version would plainly find a comparison with the version in force useful.

**Chosen**: drafts are out of scope (FR-011). Every page this feature changes is read by people who
must never see a draft.

**Why defensible**: a draft is visible only to the people who manage documents (CONTEXT.md, *Draft*),
and FS-004 already rules that no public page shows one, even to staff. Comparing a draft in the
admin preview is a real but separate need of the compliance editor. It can be raised as its own
request, and it would reuse whatever this feature builds.

**ADR:** docs/adr/0030-a-comparison-is-computed-from-the-stored-html-and-never-stored.md

### D4 — What is compared is the stored HTML

**Ambiguous**: a version holds both the Markdown a person wrote and the HTML rendered from it at
publication.

**Chosen**: the stored HTML (FR-005), with the structure of the text kept and the changes marked
within it (FR-004), and nothing added to it but the marks (FR-006).

**Why defensible**: Article XII forbids rendering Markdown at request time, and the stored HTML is
what a reader was served and what an acceptance points at (CONTEXT.md, *Version*). Comparing the
Markdown and then rendering the result would show readers a text that was never served. Producing
the marked-up result from two sanitised texts is not rendering Markdown, but it does create new
markup, so FR-006 makes the safety of the output a requirement rather than an assumption.

**ADR:** docs/adr/0030-a-comparison-is-computed-from-the-stored-html-and-never-stored.md

### D9 — The standard library is preferred to a new dependency

**Ambiguous**: producing a word-level comparison of two HTML texts is the one part of the feature
that might tempt a new package.

**Chosen**: the plan starts from Python's standard library (`difflib`) applied to the stored HTML's
text and structure, and adds a dependency only if planning finds the standard library cannot meet
FR-002 to FR-006 and SC-004, with the reason recorded under Complexity Tracking.

**Why defensible**: Articles II and VII ask for a stated justification for any new runtime
dependency. The package makes no outbound request and has few dependencies, and a comparison of two
already-sanitised texts is a well-understood problem the standard library covers.

**ADR:** docs/adr/0030-a-comparison-is-computed-from-the-stored-html-and-never-stored.md

## How changes are marked

From 014.

### Clarification, session 2026-10-26

- **Q**: How finely are changes marked: whole paragraphs, lines or words? → **A**: Words (FR-003).
  A legal change is often one word ("may" to "will"), and a paragraph marked as changed leaves the
  reader to find it.

### D5 — Changes are marked word by word

**Ambiguous**: the request says "what was added and what was removed marked in the text" and does
not say how finely.

**Chosen**: words (FR-003). A moved paragraph shows as removed in one place and added in the other.

**Why defensible**: legal rewording is often a single word, and marking whole paragraphs leaves the
reader to hunt for it. Character-level marks split words and are hard to read. Detecting moved text
is a refinement the request does not ask for, and it can be added later without changing any
address.

**ADR:** docs/adr/0030-a-comparison-is-computed-from-the-stored-html-and-never-stored.md

### D16 — Two versions that differ only in markup have no differences to show

**Ambiguous**: a link's address can change while every word stays the same. The comparison marks
words, so it would show such a text with nothing marked.

**Chosen**: two versions are "the same" when their words are, with tags removed, and the page says
there are no differences.

**Why defensible**: FR-010 asks the page to say so whenever it would mark nothing. Showing an
unmarked text without saying why leaves the reader hunting. Marking a changed address is a
different requirement, and would go back through the specification.

**ADR:** none — a behaviour of the comparison stated in the spec (FR-010) and pinned by tests

### D18 — The code review's findings

- A single paragraph of 15,000 repeated words took several seconds (SC-004). An element of more than
  2,000 words is now marked whole, removed and added, instead of word by word. No real paragraph of a
  legal document comes near that length.
- A word-less element, such as a rule, could pair with a list's wrapper and leave the removed items
  outside any list. Word-less elements are now compared by their element names and never paired.
- A removed table cell's words are shown beside the table. Accepted and documented: tables are rare in
  these documents, nothing is lost, and the output stays balanced.

**ADR:** docs/adr/0030-a-comparison-is-computed-from-the-stored-html-and-never-stored.md

## The order of the two, and the address

From 014.

### Clarification, session 2026-10-26

- **Q**: Which version is "older" when the two are given in either order? → **A**: The one
  published first (FR-008). A comparison reads the same however it was asked for.

### D14 — A comparison's address always names both versions

**Chosen**: `from` and `to` are both required, and an address missing either answers "not found".
The sketch's default for a bare address is removed.

**Why defensible**: FR-009 asks for an address built from the two versions, so that it keeps
showing the same comparison. A bare address would change meaning with every publication, and
nothing in the package links to one.

**ADR:** none — the address shape is documented in docs/pages.md and pinned by tests; it constrains nothing beyond the page

## Who can see a comparison, and nothing stored

From 014.

### Clarifications, session 2026-10-26

- **Q**: Who can see a comparison? → **A**: Anyone (FR-001). Both versions are already public on
  their own pages, and a comparison shows nothing that is not on them.
- **Q**: Is a comparison stored? → **A**: No. Both versions are immutable, so it can always be
  produced again with the same result, and nothing about it is evidence of anything.

### D8 — Comparisons are public, and the same for every reader

**Ambiguous**: the request mentions a person's own record, which is private.

**Chosen**: the comparison itself is open to every visitor (FR-001), and which comparison is
*offered* is what depends on who is reading.

**Why defensible**: both versions are already public on their own pages, so a comparison shows
nothing new. A comparison address that answered differently for different readers could not be
shared or linked from an email.

**ADR:** none — follows from versions already being public on their own pages; local to the comparison page

## Where a comparison is offered, and how a link to one reads

From 014.

### Clarifications, session 2026-10-27 (review of the prototype)

- **Q**: Does the page staff use to produce everything held about a person offer a comparison? →
  **A**: No. The maintainer saw no reason for one there. The version number on each acceptance links
  to that version's page in the admin instead.
- **Q**: How detailed is the wording of a link to a comparison? → **A**: Generic, the same wherever
  it appears. The versions it compares are shown on the comparison itself.

### D7 — "Anyone looking at a person's record" is the person themselves

**Ambiguous**: the request does not name the pages.

**Chosen**: the account area's list (FS-009), read by the person, and the page asking to agree
(FS-008), where a person who last agreed several versions ago is asked again, which is the case the
request leads with. The page staff use to produce everything held about a person (FS-010) offers no
comparison: the maintainer ruled it out on reviewing the prototype, and asked instead for each
acceptance's version number there to link to that version's page in the admin. The copy a person
downloads (FS-012) is left alone: it is a file read away from the site, and a link from it into the
site would date it.

**Why defensible**: a person's own record is where the question "what changed since I agreed" is
asked. Staff can open any comparison from the document's page if they need one.

**ADR:** none — which pages offer a comparison is the spec's scope, not an architectural rule

### D12 — Links to a comparison are worded the same everywhere

**Chosen**: every link that opens a comparison uses one short, generic wording, with no version
numbers in it. Ruled by the maintainer on reviewing the prototype ("far too detailed").

**Why defensible**: the comparison itself names both versions, so the link needs to say only where
it leads.

**ADR:** none — a wording ruling local to four templates

## Design review

From 014.

### D17 — The design review's findings

All five were taken as plan edits: a window bounding the pairing pass (high), the newer version's
wrappers as the only wrappers with a balance test, a quote-aware tag pattern, `same` comparing
words (D16), and two more checks on the comparison page. The review also found that the sketch's
document page reads the version in force with a query of its own, which is deleted.

**ADR:** none — a record of plan edits; the lasting ones are in ADR 0030

## Where the code differs

Checked against the code at the source commit. Each item names the material above that no longer matches, what the code does instead, and why where history shows it.

### A feature of its own

- **The page asking to agree shows the summaries and the comparison side by side** (014's D2, "This feature does not show it, place itself beside it, or assume it exists"). D2's "Revisit if" came about: the summaries of what changed (#132) and the comparison link are both computed in `AgreementView.get_entries()` and drawn in the same row by `mvp_compliance/templates/cotton/compliance/outstanding.html`, the link under "View document in full". The comparison itself still neither shows nor reads a summary. How the agree page arranges the two is FS-008's.

### The order of the two, and the address

- **A document with one published version has no comparison page at all** (014's clarification and FR-010, "a version compared with itself ... MUST say that the two have no differences"; FR-011's list of addresses that answer "not found"). `ComparisonView.get()` (`mvp_compliance/views.py`) answers "not found" whenever the document has fewer than two published versions, so `?from=2026.1&to=2026.1` on such a document is "not found", while the same address on a document with two or more versions shows the "nothing to mark" notice. FR-011 does not list this case. The behaviour came with the sketch, is documented in `docs/pages.md` › Comparing two versions and is pinned by `tests/test_views.py::TestComparisonPage::test_any_pair_on_a_document_with_one_published_version_answers_404`. The question of which reading is meant is open.
- **The pickers on the comparison page offer every version on both sides** (014's research, "version pickers · c-mvp.dropdown, as the version switcher uses it"). `mvp_compliance/templates/mvp_compliance/comparison.html` lists every published version under both "From" and "To", so a reader can pick a version against itself, or a "From" newer than "To", which the page silently reorders. Issue https://github.com/django-mvp/django-mvp-compliance/issues/209 covers it.

### How changes are marked

- **Long texts take longer than the target on a busy server** (014's SC-004, "about 15,000 words each ... within one second on the demo"; "The comparison", "about 0.2 seconds"). The tests in `tests/test_comparison.py::TestSpeed` hold the 15,000-word target. Issue https://github.com/django-mvp/django-mvp-compliance/issues/211 measures texts of 50,000 words, or many elements of up to 2,000 words, taking more than a second per request, with nothing cached.

### Who can see a comparison, and nothing stored

- **The comparison asks for sign-in under Django's `LoginRequiredMiddleware`** (014's clarification "Who can see a comparison? → Anyone"; FR-001). `ComparisonView` is not marked `login_not_required`, so a project that switches the middleware on sends visitors to sign in. Issue https://github.com/django-mvp/django-mvp-compliance/issues/210 covers it.
- **The comparison shares the document page's title and copies its side list** (014's research, "the comparison page's shell · DocumentView's template, its side list and actions slot"). `comparison.html` repeats `document_detail.html`'s list of documents, and its browser title is the document's name. Issues https://github.com/django-mvp/django-mvp-compliance/issues/209 (one component for the list) and https://github.com/django-mvp/django-mvp-compliance/issues/206 (the title, and an `aria-describedby` on the marked text that does nothing) cover them, and https://github.com/django-mvp/django-mvp-compliance/issues/207 the missing `lang` on both versions' text.

### Documentation

- **The glossary has no entry for a comparison** (014's "Documentation", which names `docs/pages.md`, the README and the CHANGELOG). `CONTEXT.md` defines no *Comparison*. Issue https://github.com/django-mvp/django-mvp-compliance/issues/225 covers it.
