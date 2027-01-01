# Tasks: Reading a document in your own language

**Input**: `spec.md`, `plan.md`, `research.md`, `decisions.md` in this directory.

**Format**: `[ID] [P?] [Story] Description`. Every task writes its test first and its documentation
with the story that adds the name.

## Phase 1: Foundational (blocks every story)

### Group 1 — the reader's language and the notice

- [ ] T001 Write failing tests in `tests/test_reading.py` for `ReaderLanguage`: the active language, its candidates (exact code first, then the general language; none on a site that offers no other language or whose reader is in the main language or its variant), a code the site does not recognise, and `pick()` choosing the exact row over the general one.
- [ ] T002 Add `mvp_compliance/reading.py` with `ReaderLanguage` (`active()`, `submitted()`, `candidates`, `pick()`, `lookup(versions)` reading `Translation.objects.live()` in one query, and none when there are no candidates).
- [ ] T003 Write failing tests for `TranslationNotice` (text for the document page and for the agreement page, built in the language given, the original's language named by `language_name(main_language())`) and for `TranslationQuerySet.live_at()` (the wording live at a moment, the one it replaced before that, none before the first, a wording in a language no longer offered, a draft never) in `tests/test_reading.py` and `tests/test_models.py`.
- [ ] T004 Add `TranslationNotice` to `mvp_compliance/reading.py`, `TranslationQuerySet.live_at()` and its forwarder on `TranslationManager` to `mvp_compliance/models.py`, and the Cotton component `mvp_compliance/templates/cotton/compliance/translation_notice.html` (an info alert drawing the notice text, with an optional link to the original). Every string is translatable.

**Checkpoint**: the reader's language, the notice and the history lookup exist and are tested.

---

## Phase 2: User Story 1 — A reader reads a document in their own language (P1)

**Goal**: the document's page serves the live translation for the reader's language, with the notice.

**Independent Test**: German and French offered, a live German translation: the page in German serves
its stored HTML with the notice and a link to the original; the link serves the version's HTML at the
same address; the page in French serves the original with no notice.

### Group 1 — the document page

- [ ] T005 [US1] Write failing view tests in `tests/test_views.py` for every acceptance scenario of US-1: a translation served in place of the version (stored HTML, no Markdown rendered), the notice and its link, `?original=1` serving the original with a link back, no translation or another language serving the original with no notice, a superseded version served translated with its replaced banner, a regional variant served the general translation, a translation on a pending version / in a language no longer offered / in the main language not served, a corrected wording served rather than the earlier one, the translated text marked with its `lang`, a notice document served like any, and a site offering one language or no `LANGUAGES` unchanged including its query count; plus the query count equal with and without a translation (SC-006).
- [ ] T006 [US1] Extend `DocumentView` in `mvp_compliance/views.py` and `document_detail.html` to serve the translation, the notice and the links, and to mark its `lang`.
- [ ] T007 [P] [US1] Document the reader's language, what is served and when, the notice and the `?original=1` address in `docs/pages.md` and add the `README.md` line; write the changelog fragment `changelog.d/<timestamp>_reading-in-your-own-language.md`.

### Group 2 — the demo can switch language

- [ ] T008 [US1] Add `LocaleMiddleware` to the demo's middleware after the session middleware and mount Django's `i18n` urls in `demo/urls.py`, so django-mvp's language switcher draws. Add a test to `tests_demo/test_demo.py` that the privacy policy answers in German with the notice and in French without it, and a paragraph to `docs/how-to/use-the-demo.md`.

**Checkpoint**: a reader can read a translated document in the demo.

---

## Phase 3: User Story 2 — A person agrees while reading in their own language (P1)

**Goal**: the agreement page shows translated summaries with the notice, and an acceptance records the
language and the notice.

**Independent Test**: agree on a page in German; the acceptance points at the version, holds `de` and
the notice as shown; changing the notice's catalogue entry afterwards changes nothing recorded.

### Group 1 — the record

- [ ] T009 [US2] Write failing tests in `tests/test_models.py`, `tests/test_migrations.py` and `tests/test_factories.py` for the two new fields: `record()` and `record_many()` keep the language and notice given and none by default, an existing acceptance returned untouched, both-or-neither enforced by the constraint and by `save()`, `update()`, `save()` on a recorded row and `bulk_create(update_conflicts=True)` refusing the fields, a recorded notice unchanged when the catalogue changes (SC-003), and the migration leaving every existing acceptance identical (SC-004) and reading as the original.
- [ ] T010 [US2] Add the `Shown` dataclass, `Acceptance.language` and `Acceptance.translation_notice` with their constraint, the `shown` argument on `fields_of()`, `record()` and `record_many()`, and the migration `0005_acceptance_language_and_notice.py`. Update the model factory if it lists fields.
- [ ] T011 [P] [US2] Document the two fields in `docs/models.md`, with what each is for, and write the changelog fragment naming the personal data added and the `record()` / `record_many()` change.

### Group 2 — the agreement page

- [ ] T012 [US2] Write failing tests in `tests/test_views.py` for every acceptance scenario of US-2: translated summaries and the link to the document's page in the reader's language, the notice shown once for any translated text, an original summary on a translated page marked as untranslated, an acceptance of the version recording the language and the notice exactly as printed, an acceptance on an original-only page recording neither, every acceptance from a translated page carrying them (D7), a translation corrected / put live / returned to draft between drawing and submitting recording nothing for that document and drawing the page again as changed, the submitted language deciding what is recorded, a code the site does not offer counting as a change, a single-language site drawing no hidden fields and recording as before, and the project override of `record_agreed()` receiving what was shown.
- [ ] T013 [US2] Extend `AgreementView` in `mvp_compliance/views.py` (`get_entries(reader)`, `get_context_data`, `post`, `record_agreed(versions, shown)`), `agreement.html` and the `compliance/outstanding` component as in the plan; update the demo's `DemoAgreementView` and the test project's own agreement view to the new signature.
- [ ] T014 [P] [US2] Document, in `docs/pages.md` and `docs/enforcement.md` where the agreement page is described, what the page shows in translation, what is recorded, and what a project overriding the pages or `record_agreed()` must keep (FR-019); add to the changelog fragment.
- [ ] T015 [US2] Seed the demo: a German summary on the version a seeded person is asked to agree to, and a sentence in `docs/how-to/use-the-demo.md` saying who to sign in as and in which language. Test it in `tests_demo/test_demo.py`.

**Checkpoint**: a person can agree in German and the record keeps what they were shown.

---

## Phase 4: User Story 3 — Staff produce what a person was shown when they agreed (P2)

**Goal**: the staff page and the person's copy show the language, the wording live then, and the notice.

**Independent Test**: record an acceptance on a German page, correct the German translation, produce
everything held about the person and download their copy: both show the wording live when it was given.

### Group 1 — produce and copy

- [ ] T016 [US3] Write failing tests in `tests/test_records.py`, `tests/test_personal_data.py` and `tests/test_admin.py` for every acceptance scenario of US-3: the language, the wording and summary live at that moment and the recorded notice on the staff page, in the person's readable copy and in its data; an acceptance given on the original unchanged, including the number of queries of `produce()`; a translation corrected after the acceptance not shown; a language no longer offered still producing what was shown; and a site with no acceptance that holds a language showing no new column (FR-017).
- [ ] T017 [US3] Extend `AcceptanceEntry` and `records.produce()` (one more read only when an acceptance holds a language), the `agreements` section of `personal_data.py`, and `admin/mvp_compliance/disclosure/acceptances.html`.
- [ ] T018 [P] [US3] Describe what is produced in `docs/disclosure.md` and the person's copy guide, and add to the changelog fragment.

**Checkpoint**: what a person was shown can be produced.

---

## Phase 5: Polish (no story)

- [ ] T019 Record the decisions that graduate (D1, D8, D9, D11) as `docs/adr/0033-a-recorded-notice-is-text-on-the-acceptance.md`, and give each decision in `decisions.md` its ADR verdict.
- [ ] T020 Run `makemessages` over the package and check it picks up every added string (SC-007); build the documentation; run the whole suite.
