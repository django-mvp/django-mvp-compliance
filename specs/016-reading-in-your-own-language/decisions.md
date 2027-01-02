# Decisions — 016 Reading a document in your own language

## D1 — The recorded notice is kept as text

The maintainer ruled at the spec review that recording the language alone says nothing about
whether a person was directed to the original. An acceptance given on a translated page keeps the
full text of the notice it was shown. The notice comes from a translation catalogue, which can
change after the fact, so a key or a template name would not do (FR-010, FR-011).
**ADR:** `docs/adr/0033-a-recorded-notice-is-text-on-the-acceptance.md`


## D2 — The staff page and the person's copy show it

The interpretation first left FS-004 and FS-012 unchanged. A record that no page can produce is no
evidence of anything, and G2 requires it to be producible, so both show the language, the wording
live when the acceptance was given and the recorded notice (FR-015).
**ADR:** none — follows FR-015.


## D3 — A translation that changes under the page is a change on the page

The agreement page already redraws as changed when a version is replaced between drawing and
submitting. A translation corrected, put live or withdrawn in that window is handled the same way,
so an acceptance never stands for wording the person was not shown (FR-013).
**ADR:** none — the same redraw the agreement page already does for a replaced version.


## D4 — Regional variants fall back to the general language

A reader in `de-at` with only a `de` translation is served it, as Django's own language fallback
does (US-1 scenario 6).
**ADR:** none — the fallback Django itself applies.


## D5 — The submission carries the language the page was drawn in

The edge case says what is recorded is what the submitted page showed, so the page submits the
language it was drawn in and the translations it showed. The server works out the translations that
are live in that language now and compares them with what was submitted. A difference is a change on
the page (FR-013) and nothing is recorded for that document. The main language, or no `reading` field
at all (a project's own page that does not draw it), means the page showed the original: the expected
translations are then none, and a match records no language and no notice (FR-012). Only a code that is
neither the main language nor one the site offers counts as a difference. The active language of the
submitting request only decides the language of the page drawn again.

**ADR:** none — a reading of
FR-013 and the edge case, made in code and documented in the page's own guide.

## D6 — The original is reached with `?original=1`

"The same document address" excludes a new path, so the original is the same path with `original=1`,
beside `?version=` where that is given. The link back to the translation is the same address without it.
**ADR:** none — a query parameter on a page the package already owns.

## D7 — A page that shows translated text records the notice for every acceptance made on it

FR-010 is about the page, not the document: an acceptance given on a page showing translated text
records the language and the notice. So every acceptance recorded from a submission of a page that
showed any translated text carries them, including an acceptance of a document whose own text on that
page was the original. A page that showed only the original records none (FR-012). **A page shows
translated text** when any entry's version in force has a live translation in the reader's language
(its link leads to it, so a person who never agreed before counts) or any listed change's summary is
translated. The language recorded is that of the translation shown for the version itself; for a
version whose own text was the original, it is the language of the first translated text on the page,
in the order the page lists documents.

**ADR:** none — follows FR-010 and FR-012 as written.

## D8 — Two plain columns on the acceptance, both or neither

`language` (the translation's code, for example `de`) and `translation_notice` (the words shown), both
blank by default, neither editable, with a constraint that they are both empty or both filled. Neither is
indexed: no page filters or orders by them, and the staff page reads them with the row it already reads
(Article IX). Both say what they are for in their `help_text` (Article XIV).

**ADR:** `docs/adr/0033-a-recorded-notice-is-text-on-the-acceptance.md`
recorded notice is text on the acceptance.

## D9 — The wording live at the moment is found from the history, never stored on the acceptance

`produce()` reads the wordings that have been live (not drafts) of the versions and languages the
acceptances hold, once, and takes for each acceptance the one with the latest `published_at` at or
before `accepted_at`. An acceptance names the language and is given at a known moment, so no column
naming a translation is added: it could not be as exact as the history already is, and it would be a
second source for the same fact (Article III). No queryset method is added: one moment cannot serve one
query for many acceptances.

**ADR:** `docs/adr/0033-a-recorded-notice-is-text-on-the-acceptance.md`

## D10 — An original summary on a translated page is marked untranslated

Where a version's translation has no summary of its own, the page shows the original summary with the
label "Not translated", so a reader is never told a summary is a translation when it is not. The mark
is shown only when the page shows translated text somewhere (FR-008).

**ADR:** none — wording on one
component.

## D11 — Two wordings of the notice, one class

The document's page says the text is a translation, that the original governs and links to it. The
agreement page says the same and points at each row's "Read the original" link. Both are built by
`TranslationNotice`, which gives the text the page prints and the text an acceptance keeps, so the
words recorded cannot drift from the words shown. What is recorded is the agreement page's notice.
**ADR:** `docs/adr/0033-a-recorded-notice-is-text-on-the-acceptance.md`

## D12 — `record_agreed(versions)` keeps its signature and reads what was shown from the view

`post()` sets `self.shown` (a `TranslationShown`, or `None` when the page showed only the original) before it calls
`record_agreed(agreed)`, and the base method passes `shown=self.shown` to `record_many()`. An override
that calls `super()` keeps recording the language and notice with no change; one that does not has to
read `self.shown`, and the documentation says so (FR-019). Changing the signature would break every
existing override on a site that offers one language, against FR-017 and SC-005.

**ADR:** none — a detail of one page, sealed inside one view.

## D13 — A site that offers no other language pays nothing

With `LANGUAGES` not set, or only the main language offered, no query is added, no field is drawn on the
agreement page and no column is shown on the staff page or in the person's copy (FR-017). Where other
languages are offered, the document page makes one extra read whether or not a translation exists
(SC-006), and the agreement page one, for every document on it together.
**ADR:** none — a detail of one page, sealed inside one view.

## D14 — An optional-only page keeps today's behaviour

A submission that leaves nothing required redirects on before the page is drawn again as changed, as
it does now. So a translation changing under a page that lists only optional documents does not redraw
it: what is recorded is still what the person submitted, checked against D5 for each document agreed to
(a changed one is dropped from `agreed`). The changed-redraw tests use a required document.
**ADR:** none — a detail of one page, sealed inside one view.

## D15 — The window between the comparison and the write is accepted

The comparison of what was shown with what is live and the write are not locked together, as for a
replaced version today. A translation corrected in that one request is recorded against what the person
did see, and the history (D9) still identifies the wording they were shown by its moment.

**ADR:** none — a detail of one page, sealed inside one view.

## D16 — The page-template guard lists the notice component

`test_the_page_template_is_the_document_page` lists every file under `cotton/compliance`, so it names
`translation_notice.html` now. The list is the behaviour the test pins (every page template is checked
for translatable strings); a new component joins it.

**ADR:** none — a detail of one page, sealed inside one view.

## D17 — The original leads back to the translation with a notice of its own

FR-006 asks that the reader can return to the translation. When `?original=1` is given and a translation
exists for the reader, the page draws an info alert built by `TranslationNotice.for_original`: it says this
is the original and names the translation's language, with a link to the same address without `original`.
The alert is drawn inline in `document_detail.html`, because the notice component's link prop is the
original's address and a link to a translation is not that. With no translation nothing is drawn. The
translations are read whenever the reader has a candidate language, `?original=1` or not, so the link can be
offered (D13). **Revisit if** a third page needs a link that is not to the original: give the component a
generic address prop then.

**ADR:** none — a detail of one page, sealed inside one view.

## D18 — What a submission records follows what the submitted page drew

When a submission carries a translation that no longer matches (D5), the entry is dropped from what is
agreed. `AgreementView.get_shown()` is given the entries that still match, so a change under one
document never puts a language on an acceptance for a translation the person was not shown. The
submitted page still counts as one that carried the notice: an acceptance of an original-only document,
made in a submission where another document's translation was corrected after the page was drawn,
records the notice and the language the page was drawn in (FR-010). A translation first put live after
the page was drawn leaves nothing drawn to count, and the page showed only the original (FR-012).

**ADR:** none — a detail of one page, sealed inside one view.

## D19 — Every row links to its original once the page shows translated text

The notice tells the reader to use "Read the original" beside a document. So the link is drawn on every row
of a page that shows translated text somewhere (`shows_translation`), including a row whose own version has
no translation, where it leads to the same wording the row's other link does. The component draws the link
only when given `original`, so a project's own page that passes nothing draws none. The component's
`translation` prop sets `hreflang` on the link to the document, the language of the page it leads to.
**Revisit if** a row without a translation should not offer the link.

**ADR:** none — a detail of one page, sealed inside one view.

## D20 — A write that fails draws the page again for the reader's current language

`post()` reads the entries in the language the submitted page was drawn in, to compare and to record. The
page drawn again after a failed write shows the person their own current language, with fresh `reading` and
`shown` fields, so the entries are read again for it. The other paths already read them again after the
write. **Revisit if** the failed path needs to avoid the extra reads.

**ADR:** none — a detail of one page, sealed inside one view.

## D21 — The staff page and the person's copy name the language and draw the history wording

The agreements section keeps the language as its code in the data for other software and as its name on
the readable page. An acceptance given on the original has nothing in the four added columns (language,
wording live then, summary live then, notice), and the columns and the longer descriptions appear only
while some acceptance holds a language, as the address column does (FR-017). The person's readable copy
draws the language, summary, folded wording and notice beside the original wording line.

**ADR:** none — a detail of one page, sealed inside one view.
