# Research — 016 Reading a document in your own language

## Assumptions checked

Run on `main` at `14881cf`, 2026-11-10, against the demo seeded with `seed_demo`.

- **The document's page is routed and renders.** `/legal/privacy-policy/` answers 200 with a
  request in German. It serves the version's own stored HTML and not the live German translation,
  as expected before this feature.
- **The agreement page is routed and renders** for a signed-in person: `/legal/agree/` answers 200.
- **Live translations can be read.** `Translation.objects.live()` returns the demo's three: the
  privacy policy 2026.1 in German, and the impressum 2025.1 in German and Spanish. Spanish is not
  in the demo's `LANGUAGES`, so the demo already holds the "language no longer offered" case.
- **A translation keeps what this feature needs to serve and identify it.** `Translation` holds
  `language`, `html` (stored at publication), `summary`, `status`, `published_at` and
  `with_replaced_at()`, so the wording live at a given moment can be found.
- **An acceptance holds nothing about language today.** Its fields are `user`, `subject`, `version`,
  `accepted_at` and `ip_address`.
- **The demo cannot switch language yet.** It sets `LANGUAGES` to English, German and French but
  installs no `LocaleMiddleware`, so every request runs in the main language. The demo needs one
  for this feature to be seen. That is a demo change, not a package one (FR-001).
- **The pages' existing tests pass:** 346 tests selected by document page, agreement and
  translation, all green.

## Planning notes

There is no `planning-notes.md` for this feature. Nothing to answer.

## Findings on the branch as it stands (2027-01-01)

- **The one-page wording lookup.** `DocumentView.get_version()` reads the version with one query
  (`published().with_replaced_at()`); the page template prints `version.html`. Serving a translation
  means one more read of `Translation.objects.live()`, which already joins the version's status.
- **The language helpers exist.** `main_language()`, `offered_languages()` (every `LANGUAGES` code but
  the main one, and nothing while `LANGUAGES` is not overridden) and `language_name()` are in
  `models.py`. `{% wording_language %}` marks the original's `lang`.
- **The agreement page reads in four queries** (`AgreementView.get_entries()`); each entry holds the
  `document`, the `version` in force, `optional`, `changes` (versions with a summary) and `since`.
  `record_agreed(versions)` is the one write and the documented override point; the demo overrides
  it (`demo/views.py`) and the test suite patches it (`tests/test_views.py`); the test project's own agreement page is a function view with no override.
- **The acceptance holds five fields** and is guarded by `Acceptance.save()`, the queryset's
  `update()`, `delete()` and `bulk_create()`. `record()` and `record_many()` both build the row
  through `Acceptance.objects.fields_of()`, so a new field is added in one place.
- **What staff and the person see** comes from `records.produce()` (`AcceptanceEntry`, one query) and
  the `agreements` section in `personal_data.py`, whose columns and rows are the same for the page
  and the downloaded data. The section already adds the address column only when an acceptance holds
  one; the language columns follow that pattern.
- **Translation history is enough to identify a wording.** Every wording keeps `published_at`, and a
  replaced one stays as `superseded`, so the wording live at a moment is the latest of the version's
  wordings in that language with `published_at` at or before it. No column on the acceptance names a
  translation (decision D9).
- **django-mvp already ships the language switcher** (`mvp/actions/language-switcher`, drawn once
  `LocaleMiddleware` is installed and `set_language` reverses), and `PreferencesMiddleware` honours a
  signed-in person's stored language. The demo only has to install `LocaleMiddleware` and mount
  Django's `i18n` urls (Article VIII keeps that wiring in the demo).
- **The demo seeds the cases.** Privacy policy 2026.1 in German, Terms of use next version with German
  live, the impressum in German and Spanish (Spanish is not in the demo's `LANGUAGES`).

## What already exists

One line each: where the search stopped, and what it found.

- **Reader's language** — step 3: Django's `get_language()`, `get_supported_language_variant` and
  `check_for_language`; the package's own `main_language()` and `offered_languages()`. New code is only
  the regional fallback (`de-at` → `de`) and the choice between two rows, in one small class.
- **Live translations of a published version** — step 2: `Translation.objects.live()`. One queryset method, `for_reader()`, narrows it to the reader's languages.
- **The wording live at a moment** — step 2: `Translation.with_replaced_at()` gives when a wording was
  replaced. The history is read in Python from `published_at` in `produce()`: one query for all acceptances,
  where the annotation would repeat a subquery per row. No new method.
- **The notice** — step 2: `<c-alert>` (daisy-cotton) and the alert the replaced-version banner already
  uses. New code: the wording of the notice, which has to exist once as text so it can be shown and
  recorded in the same words (`TranslationNotice`), and one Cotton component to draw it.
- **Language mark on translated text** — step 2: the `lang` attribute the page already sets through
  `{% wording_language %}`. The translation's own code goes in the same attribute.
- **Recording the language and notice** — step 2: `Acceptance.objects.fields_of()` is the one place
  an acceptance's fields are built; both `record()` and `record_many()` call it. Two columns are added
  there and a `Shown` value passes them in.
- **Detecting a change between drawing and submitting** — step 2: the page's `listed` hidden field and
  the `changed` redraw already exist. A second hidden field, `shown`, carries the translations drawn.
- **A language switcher in the demo** — step 3: django-mvp's `mvp/actions/language-switcher`. No new
  component.
- **Showing the language and notice to staff and in the person's copy** — step 2: `AcceptanceEntry`,
  `records.produce()` and the `agreements` section's conditional address column. Extended, no new
  section or template.
- **A translation package** — step 6, turned down: `django-modeltranslation` was already ruled out in
  FS-015 (`docs/explanation/why-translations-are-not-built-on-a-translation-package.md`).
