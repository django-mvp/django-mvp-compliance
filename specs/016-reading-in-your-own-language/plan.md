# Implementation Plan: Reading a document in your own language

**Branch**: `016-reading-in-your-own-language` | **Date**: 2027-01-01 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/016-reading-in-your-own-language/spec.md`

## Summary

Serve FS-015's live translations to readers. The document page shows the translation for the reader's
active language, with a notice and a link to the original at the same address. The agreement page does
the same for the summaries it lists. An acceptance given on a page that showed translated text keeps
the language shown and the words of the notice, as plain text on the acceptance. Staff and the person's
copy show both, with the translated wording and summary live at the moment it was given, found from
FS-015's history.

## Technical Context

**Language/Version**: Python 3.12 and 3.13, Django 5.2, 6.0 and 6.1.

**Primary Dependencies**: Django, django-mvp, daisy-cotton. Nothing new.

**Storage**: Two columns on `Acceptance` (`language`, `translation_notice`), one migration, 0005.

**Testing**: pytest with the repo's factories. Mirrors `docs/contributing/standards/testing.md`.

**Target Platform**: a Django package; the demo project exercises it in a browser.

**Project Type**: reusable Django package with a demo project.

**Performance Goals**: the document page adds one query on a multi-language site, whether or not a
translation exists (SC-006); the agreement page adds one for all documents together.

**Constraints**: no request-time Markdown (Article XII); an acceptance is never written twice (XI);
no outbound request (XIV); every string translatable and none claims compliance (VIII, XIII).

**Scale/Scope**: a handful of documents, each with a few translations.

## Constitution Check

- **I Testing**: each story test-first; the recorded-notice guard has a test that reinstates the
  defect (a catalogue change altering what is kept). Passes.
- **II/III Simplicity and anti-abstraction**: one new module (`reading.py`) holding two small classes
  that each have two callers. No registry, no base class. No new dependency. Passes.
- **IV Integration-first**: acceptance scenarios are driven through the views with a client.
- **V Security**: the submission's language and translation ids are checked against what the server
  reads; nothing submitted is stored except a code checked against the site's languages. The notice is
  produced by the server, never copied from the request. Output is escaped by the template layer.
- **VI Documentation**: README, CHANGELOG fragments, the pages guide, the data model, the disclosure
  and copy guides, a demo guide entry and an ADR, in the story that adds each name.
- **VIII i18n**: every string uses `gettext`; `makemessages` over the package runs clean; the demo is
  not translated.
- **IX Data model**: both fields have `verbose_name` and `help_text`; neither is indexed (D8).
- **X Cohesion**: `ReaderLanguage` and `TranslationNotice` are classes; the lookups are queryset methods.
- **XI Immutability**: the fields are written at creation only. `update()`, `save()` and `bulk_create(update_conflicts=True)` on a recorded
  row already refuse and the existing tests cover them. An existing acceptance is returned untouched.
- **XII Stored HTML**: the translation's `html` is served as stored.
- **XIII No claim**: wording says what a translation is and what governs, never that anything complies.
- **XIV Personal data**: the language and notice are declared in their `help_text` and named in the
  CHANGELOG entry.
- **XV Compatibility**: `record()` and `record_many()` gain an optional argument and `AgreementView`
  gains `self.shown` (D12). Recorded in the CHANGELOG. The migration adds two blank columns and touches no row.

No violations. Complexity Tracking is empty.

## Design

### The reader's language (`mvp_compliance/reading.py`, new)

```python
@dataclass(frozen=True)
class ReaderLanguage:
    code: str                      # the active language, e.g. "de-at"
    @classmethod
    def active(cls) -> "ReaderLanguage": ...           # get_language()
    @classmethod
    def submitted(cls, code: str) -> "ReaderLanguage | None": ...   # None for a code that is neither the main language nor offered
    @property
    def candidates(self) -> tuple[str, ...]: ...       # offered; exact code first, then general ("de-at", "de"); the main language's own code is dropped
    def pick(self, translations: Iterable[Translation]) -> Translation | None: ...  # best candidate's row
```

`candidates` is empty while `offered_languages()` is empty (single-language site, FR-017); a reader in
the main language is left with no candidate because the main language is dropped, and an `en-gb` reader
with no `en-gb` translation still gets the original. The one read is a queryset method,
`TranslationQuerySet.for_reader(candidates)`, on `live()`, returning the rows for the versions asked
about; `ReaderLanguage.lookup(versions)` calls it and returns `{version_pk: Translation}`. With no
candidates it returns `{}` and does not query (D13).

```python
@dataclass(frozen=True)
class TranslationNotice:
    original_language: str         # language_name(main_language())
    link_label: str                # "Read the original"
    @classmethod
    def for_document(cls) -> ...   # text + link label, for the document's page
    @classmethod
    def for_agreement(cls) -> ...  # text that points at each row's link
    text: str                      # the words: what the page prints and an acceptance keeps
```

Both are built inside `translation.override(reader.code)` so the recorded words are the submitted
page's words (D5, D11).

### Model and record (`models.py`, migration 0005)

`Acceptance.language` (CharField(15), blank, default "", editable False) and
`Acceptance.translation_notice` (TextField, blank, default "", editable False). Constraint
`acceptance_language_with_its_notice`: both empty or both filled. `TranslationShown(languages, notice)` is a frozen
dataclass beside `Acceptance`: the notice once, and the language for each version (D7). `fields_of(...)`
takes `shown` and adds both fields for its version; `record()` and `record_many()` take `shown`
(`record_many` is one write). The existing acceptance of a version is returned untouched (Article XI).

`TranslationQuerySet.for_reader(candidates)` and its forwarder on `TranslationManager`.

### Document page (US-1)

`DocumentView.get_context_data` adds `reading` (the served `Translation` or `None`), `notice`,
`original_url` and `translation_url`. `?original=1` forces the original (D6). `document_detail.html`
prints `translation.html` in a `lang=<translation language>` wrapper, or `version.html` as now, and a
new Cotton component `compliance/translation_notice` above it. The replaced-version banner is
untouched. The page takes one extra read on a multi-language site (SC-006).

### Agreement page (US-2)

`AgreementView.get_entries(reader=None)` reads the translations for every document's version in force
and every listed change in one query, attaches `shown_summary` and `summary_translated` to each change
version, and gives each entry a `translation` and a `shown` signature: the translation pk, or none, for
the version in force and for each listed change. A page shows translated text when any entry has a
translation of its version in force or a translated summary (D7). The component
`compliance/outstanding` gains a `reading` prop (default empty, so an override that does not pass it
still draws the original) that prints the translated summaries, the untranslated mark (D10) and a
"Read the original" link; `agreement.html` draws the notice once above the list and adds hidden
`reading` and `shown` fields (only when the site offers other languages).

`post()` reads the submitted `reading` and `shown`, recomputes the entries for that language, drops
any entry whose `shown` signature differs from the submitted one from `agreed` and draws the page
again as changed (FR-013, D5; the main language or no field means the original). It sets `self.shown`
(a `TranslationShown`, or `None` when the page showed only the original) and calls `record_agreed(agreed)` with its
signature unchanged; the base method passes `self.shown` on (D7, D12).

### Staff page and the person's copy (US-3)

`AcceptanceEntry` gains `language`, `notice`, `translated_wording` and `translated_summary`.
`produce()` reads the wordings that have been live for the acceptances that hold a language in one
further query, and takes each acceptance's by `published_at` at or before `accepted_at` in Python (D9).
`personal_data.py`'s `agreements` section adds four columns (the language shown, the
wording live then, the summary live then, the notice shown) only when some acceptance holds a language, the way it already
adds the address (FR-017). `acceptances.html` shows them.

### Demo

`LocaleMiddleware` after the session middleware, Django's `i18n` urls so django-mvp's switcher draws,
and `DemoAgreementView` keeps its override unchanged. `seed_demo` gets a German summary on the
version a seeded person is asked to agree to, and one acceptance recorded on a German page, so the
staff page has something to produce. The demo's guide says how to see it.

## Source Code

```text
mvp_compliance/
├── reading.py                                  # new: ReaderLanguage, TranslationNotice
├── models.py                                   # Acceptance fields, TranslationShown, for_reader, record/record_many
├── migrations/0005_acceptance_language_and_notice.py
├── views.py                                    # DocumentView, AgreementView
├── records.py, personal_data.py                # staff page and the copy
└── templates/
    ├── cotton/compliance/translation_notice.html   # new
    ├── cotton/compliance/outstanding.html
    ├── mvp_compliance/document_detail.html, agreement.html
    └── admin/mvp_compliance/disclosure/acceptances.html
demo/ (settings, urls, views, seed_demo)
tests/ test_reading.py (new), test_models.py, test_views.py, test_records.py, test_personal_data.py,
       test_migrations.py, test_factories.py if the factory gains the fields
docs/ pages.md, models.md, disclosure.md, how-to/use-the-demo.md, adr/0033-*.md
changelog.d/ one fragment per story
README.md
```

**Structure Decision**: one new module for the two classes that both pages share; everything else
extends the module that already owns it.

## Complexity Tracking

Empty.
