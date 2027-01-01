# Decisions — 016 Reading a document in your own language

## D1 — The recorded notice is kept as text

The maintainer ruled at the spec review that recording the language alone says nothing about
whether a person was directed to the original. An acceptance given on a translated page keeps the
full text of the notice it was shown. The notice comes from a translation catalogue, which can
change after the fact, so a key or a template name would not do (FR-010, FR-011).

## D2 — The staff page and the person's copy show it

The interpretation first left FS-004 and FS-012 unchanged. A record that no page can produce is no
evidence of anything, and G2 requires it to be producible, so both show the language, the wording
live when the acceptance was given and the recorded notice (FR-015).

## D3 — A translation that changes under the page is a change on the page

The agreement page already redraws as changed when a version is replaced between drawing and
submitting. A translation corrected, put live or withdrawn in that window is handled the same way,
so an acceptance never stands for wording the person was not shown (FR-013).

## D4 — Regional variants fall back to the general language

A reader in `de-at` with only a `de` translation is served it, as Django's own language fallback
does (US-1 scenario 6).

## D5 — The submission carries the language the page was drawn in

The edge case says what is recorded is what the submitted page showed, so the page submits the
language it was drawn in and the translations it showed. The server works out the translations that
are live in that language now and compares them with what was submitted. A difference is a change on
the page (FR-013) and nothing is recorded for that document. A code that is not a language the site
offers counts as a difference. The active language of the submitting request only decides the language
of the page drawn again. **ADR:** none — a reading of FR-013 and the edge case, made in code and
documented in the page's own guide.

## D6 — The original is reached with `?original=1`

"The same document address" excludes a new path, so the original is the same path with `original=1`,
beside `?version=` where that is given. The link back to the translation is the same address without it.
**ADR:** none — a query parameter on a page the package already owns.

## D7 — A page that shows translated text records the notice for every acceptance made on it

FR-010 is about the page, not the document: an acceptance given on a page showing translated text
records the language and the notice. So every acceptance recorded from a submission of a page that
showed any translated text carries them, including an acceptance of a document whose own text on that
page was the original. A page that showed only the original records none (FR-012). The language is the
translation language of the first translated text on the page, in the order the page lists documents.
**ADR:** none — follows FR-010 and FR-012 as written.

## D8 — Two plain columns on the acceptance, both or neither

`language` (the translation's code, for example `de`) and `translation_notice` (the words shown), both
blank by default, neither editable, with a constraint that they are both empty or both filled. Neither is
indexed: no page filters or orders by them, and the staff page reads them with the row it already reads
(Article IX). Both say what they are for in their `help_text` (Article XIV). **ADR:** 0033 — the
recorded notice is text on the acceptance.

## D9 — The wording live at the moment is found from the history, never stored on the acceptance

`TranslationQuerySet.live_at(moment)` finds, for a version and a language, the wording with the latest
`published_at` at or before the moment. An acceptance names the language and is given at a known
moment, so no column naming a translation is added: it could not be as exact as the history already
is, and it would be a second source for the same fact (Article III). **ADR:** 0033.

## D10 — An original summary on a translated page is marked untranslated

Where a version's translation has no summary of its own, the page shows the original summary with the
label "Not translated", so a reader is never told a summary is a translation when it is not. The mark
is shown only when the page shows translated text somewhere (FR-008). **ADR:** none — wording on one
component.

## D11 — Two wordings of the notice, one class

The document's page says the text is a translation, that the original governs and links to it. The
agreement page says the same and points at each row's "Read the original" link. Both are built by
`TranslationNotice`, which gives the text the page prints and the text an acceptance keeps, so the
words recorded cannot drift from the words shown. What is recorded is the agreement page's notice.
**ADR:** 0033.

## D12 — `record_agreed()` takes what was shown, and an override has to pass it on

`record_agreed(versions, shown)` replaces `record_agreed(versions)`. The package is pre-1.0 and keeps
no compatibility aliases (Article XV): an override written for the old signature fails loudly, and the
CHANGELOG names the change, rather than recording acceptances with the language and notice dropped.
**ADR:** none.

## D13 — A site that offers no other language pays nothing

With `LANGUAGES` not set, or only the main language offered, no query is added, no field is drawn on the
agreement page and no column is shown on the staff page or in the person's copy (FR-017). Where other
languages are offered, the document page makes one extra read whether or not a translation exists
(SC-006), and the agreement page one, for every document on it together.
**ADR:** none.
