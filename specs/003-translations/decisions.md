# FS-003 decisions

Built from:

- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/015-translations-of-a-version/decisions.md (all of it: D1 to D10)
- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/015-translations-of-a-version/spec.md (its Clarifications, session 2026-11-06, every question and answer)

Each section below keeps its own numbers. A D-number, and an FR-, SC- or US-number, belongs to the old specification 015 (translations of a published version, now FS-003), the only source of this file; N1 names the maintainer's planning note in [planning-notes.md](planning-notes.md), and a code such as TRN-001 names a finding of the code review recorded in that specification. Where the text names an old specification in its "FS-0NN" form and means a subject the package has now, it carries the new number of the specification that holds that subject; where it means the old specifications themselves, the prefix is dropped. An R-number ("R7") is an item of `docs/ROADMAP.md`. An "Article" is an article of `CONSTITUTION.md`, numbered as it was when the section was written. Issue and pull request numbers are this repository's: #155 is the issue 015 was written for, and #156 the issue for serving translations to readers. File and line references point at the code as it stood when each section was written; what the code does now is in [decisions.md](decisions.md), "Where the code differs".

## Translation packages

From 015.

### D1 — django-modeltranslation and django-parler are not used

Research N1. Both keep one mutable wording per language. django-modeltranslation also puts it on
the version's own row, which the immutability guard refuses, and needs migrations generated per
site inside the installed package.

**ADR:** none — a package choice recorded in research, nothing downstream inherits it.

## The languages offered

From 015.

### Clarifications, session 2026-11-06

- **Q**: Which languages can a version be translated into? → **A**: Those in the site's `LANGUAGES`
  other than `LANGUAGE_CODE` (FR-001). The package keeps no list of its own, and a version's own
  text is taken to be in the main language. Until a site sets `LANGUAGES` itself none are offered,
  because Django's built-in default lists every language it ships.

### D4 — No language is offered until the project sets `LANGUAGES`

Django's built-in default lists every language it ships, and no site offers all of them. With no
override, nothing about translations appears. Approved by the maintainer at the plan review.

**ADR:** none — a default documented on the authoring page, local to this feature.

## A translation and its wordings

From 015.

### Clarifications, session 2026-11-06

- **Q**: Can a live translation simply be overwritten when a mistake is found? → **A**: No (FR-008).
  A person may agree while reading the translation, and G2 says what they saw must be producible
  later. A correction replaces it from then on, and the earlier wording is kept.
- **Q**: Does a translation need a new version to be published? → **A**: No. That is the point of
  the feature. The version and its acceptances are never touched (FR-007).
- **Q**: Is the summary translated? → **A**: Yes, when the version has one (FR-002). A returning
  reader is shown the summary when asked to agree again, and #156 will show it in their language.
- **Q**: Does a new version inherit the translations of the one it replaces? → **A**: No. Its
  wording is different, so a carried-over translation would translate text it does not contain.
- **Q**: Is a second translation in a language that already has one refused? → **A**: There is no
  second translation to refuse: a wording added in that language is a correction of the one that
  exists (FR-003).

### D2 — One model, one row per wording

The rows for one version and one language are that version's translation into the language. The
current row is the live wording and each superseded row an earlier one, kept with the times it was
live, because a person may agree while reading a translation (#156) and G2 requires that what they
saw can be produced later. It mirrors document and version, and reuses their guard and admin
pattern rather than adding a second parent model.

A wording added for a language that already has a translation is a correction of it (FR-003,
approved by the maintainer at the plan review). Two drafts for one language are both kept, as the
spec's edge case on simultaneous corrections requires.

**ADR:** docs/adr/0032-a-translation-keeps-every-wording-it-has-had.md

### D6 — Indexes on `Translation`

The partial unique on `(version, language)` for the current row serves `live()` and the version
page. A composite `(version, language, published_at)` serves the history and the `replaced_at`
subquery. `publisher_subject` is indexed as on `Version`, for finding what a removed account put
live. `language` gets no index of its own: nothing filters on it without the version.

**ADR:** none — local to this model.

### D10 — `Version.same_wording` became a module function

`Translation` needs the same comparison, so it moved to `mvp_compliance.models.same_wording`. No
alias is kept (Article XV); the CHANGELOG records it.

**ADR:** none — a move of one helper.

## Live, and frozen

From 015.

### D3 — Live is derived, not stored

A translation is live when its row is not a draft and its version is published. One put live on a
pending version therefore goes live with the version, with no hook on `Version.publish()`.

Frozen is wider than live: a wording is frozen from the moment it is put live, whatever its
version's status, because otherwise code could rewrite a wording, or its stored HTML, between being
put live and being served (code review TRN-001). Returning a pending version to draft is the one
sanctioned change, made through the base manager. The test an earlier group wrote asserting the
opposite was inverted with the fix.

**ADR:** docs/adr/0032-a-translation-keeps-every-wording-it-has-had.md

### D5 — `Translation` has its own guard, and `Version` is left alone

A shared abstract base was planned and dropped at design review. Django removes abstract bases from
the models it builds for migrations, so a guard that reaches its frozen fields through the base
would stop refusing writes there, or crash. `Translation`'s guard names `Translation`, as
`Version`'s names `Version` and `Acceptance`'s names `Acceptance`.

**ADR:** none — it applies an existing ADR (0004) to a new model.

## The pending state

From 015.

### Clarifications, session 2026-11-06

- **Q**: Can a translation be prepared before its version is published? → **A**: Yes, once the
  version is locked for translation (FR-019), and never while it is a draft. A draft's wording can
  still change, and a translation of wording that later changes would go live translating text that
  was never published.
- **Q**: Who may lock a version for translation, or return it to draft? → **A**: Holders of the
  permission to publish (FR-019, FR-022). Locking fixes the wording, which is the decision
  publishing makes.
- **Q**: What happens to translations when a pending version returns to draft? → **A**: Those put
  live return to draft with their wording (FR-022), so they are read again against the corrected
  version before they go live.

### D8 — A pending state, between draft and published

The maintainer ruled at the plan review that a version is never translated while it is a draft,
and asked for a state that locks its wording while translations are drafted. Pending freezes the
wording and summary, and is otherwise a draft: no number, no standing, invisible to readers,
discardable. Locking and returning need the permission to publish. `published()` and
`is_published` mean current or superseded only, so every reader of them ignores pending.

**ADR:** docs/adr/0031-a-version-can-be-locked-for-translation-before-it-is-published.md

### D7 — Discarding a version takes its translations without their permissions

The admin checks delete permission on everything a delete removes. A translation put live on a
pending version is not deletable by itself, so the version's discard would be refused.
`VersionAdmin` drops translations from that check: discarding a draft or pending version is the
version's own permission (FR-006).

**ADR:** none — local to this admin.

## Who may translate

From 015.

### Clarifications, session 2026-11-06

- **Q**: Who may translate? → **A**: Holders of a permission of its own (FR-010). A translator is
  often an outside agency rather than the person who decides the wording.

## Signals

From 015.

### Clarifications, session 2026-11-06

- **Q**: What does a project learn of these changes? → **A**: A signal for each change of state,
  sent after it commits (FR-023), so a project can, for instance, send a version that becomes
  pending to be translated.

### D9 — A signal for every change of state

The maintainer's instruction at the plan review, so a project can, for instance, translate a
version automatically when it becomes pending. Each is sent after commit with `send_robust`, as
`version_published` is.

**ADR:** none — it applies ADR 0016 to the new changes of state.

## Where the code differs

Checked against the code on the branch this specification was written on.

### The languages offered

The research's rule is what `offered_languages()` and `main_language()` in `mvp_compliance/models.py` do: the site's `LANGUAGES` less the main language, read when called, and nothing while `LANGUAGES` is not overridden. When `LANGUAGE_CODE` matches no entry of `LANGUAGES`, `main_language()` returns it as written, so every listed language is offered. `Translation.language` is a plain `CharField` with no `choices`, so a change to `LANGUAGES` makes no migration. `docs/authoring.md` says the demo project offers English and German. `demo/settings.py` offers French as well.

### A translation and its wordings

Research, "Approach", says refusals from code raise `TranslationError`. The code uses three exceptions. `TranslationError` comes only from `Translation.save()`, through `refuse_if_untranslatable()`, when a wording is created for a draft version, in the main language or in a language the site does not offer, or is moved to another version or language. `Translation.publish()` raises `PublishError` when the wording is not a draft, its language is no longer offered, its version is a draft, it has a summary the version lacks, it renders to nothing, or its wording and summary both say exactly what the current wording says. `PublishedTranslationError` is raised for a change to, or a deletion of, a wording that has been live. The refusal of an identical wording is not in the old specification; a correction to the summary alone goes live.

`Translation.publish()` renders the HTML from the instance's own `markdown` and does not compare it with the stored row, as `Version.publish()` does with `refuse_if_changed_since_read()`. Issue https://github.com/django-mvp/django-mvp-compliance/issues/219 covers it.

Research, "What already exists", says the frozen-field guard was to be extracted into a shared base used by both models. D5 records why that was dropped. `TranslationQuerySet` (`update`, `delete`, `bulk_create`) and `Translation.save()`, `Translation.delete()` are a guard of their own, and `Translation.delete()` reads the stored row where `Version.delete()` reads the instance. Issue https://github.com/django-mvp/django-mvp-compliance/issues/229 proposes sharing the guards and the admin pages.

### Live, and frozen

"Live" is `TranslationQuerySet.live()`: a current wording whose version is current or superseded. `Translation.live_since`, not in the old specification, gives the moment a reader could first have been served a wording: the later of the moment it was put live and the moment its version was published, and nothing for a draft, for a wording of a version not yet published, or for a wording replaced before its version was published.

Discarding a pending version deletes the wordings put live on it through the foreign key's cascade, which goes past `TranslationQuerySet.delete()`. ADR 0032 says a live wording is never deleted and does not name this route. Issue https://github.com/django-mvp/django-mvp-compliance/issues/219 asks for the exception to be written down.

### The pending state

The old specification has returning a pending version to draft keep each translation's wording. `Version.return_to_draft()` keeps each returned wording's `markdown` and `summary`, and clears its stored HTML, the moment it was put live and who put it live (`publisher`, `publisher_subject`). Putting it live again records them anew.

`Version.lock_for_translation()` refuses, besides anything that is not a draft, a draft that renders to nothing, one that says exactly what the version in force says, and an instance whose wording differs from the stored row (`refuse_if_changed_since_read()`). The old specification names none of these.

A version's status is in neither `PUBLISHED_FROZEN_FIELDS` nor `PENDING_FROZEN_FIELDS`, so `update(status=...)` can move a version between draft and pending without `lock_for_translation()` or `return_to_draft()`. Issue https://github.com/django-mvp/django-mvp-compliance/issues/219 covers it. The lock and return-to-draft confirmation pages check `publish_version` but not view permission, and are offered in states that do not allow the action: issue https://github.com/django-mvp/django-mvp-compliance/issues/221.

### Who may translate

As the research says, `publish_translation` is checked by `TranslationAdmin.publish_view` and by nothing else, and writing a draft uses Django's `add_translation` and `change_translation`. A translator also needs `view_version` to reach a version's page, where the links to add and correct a translation are (`docs/authoring.md`, "Who can do what").

### The admin

The old specification asks that a translation in a language the site no longer offers, or in the main language after it changes, be shown as such in the admin. `VersionAdmin.translation_list` lists such a wording after the offered languages, with a link to it and no link to add or correct, and marks it only with a `data-translation-kept` attribute. No words on the page say why the row is different.

### Signals

The old specification lists a signal for "a translation put live". `translation_published` is sent when a wording is put live, and is not sent again when the pending version it was put live on is published. `version_published` announces that moment (`docs/announcing.md`, "Every signal"). `translation_returned_to_draft` is sent once for each wording a return sends back, before `version_returned_to_draft`, and a wording that was already a draft is not announced. A wording superseded by a correction has no signal of its own: it is the `replaced` argument of `translation_published`.
