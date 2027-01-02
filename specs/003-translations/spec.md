# FS-003: Translations of a version

**Serves**: G4 (Documents can be published in more than one language), G1 (A legal document is reworded and published without touching the repository or waiting for a deploy), G2 (What a person agreed to can be produced later, exactly as they saw it)

A compliance editor adds a translation of a version into any language the site offers, and corrects it later, from the admin and without a deploy or a new version. A version can be translated once its wording is settled and never while it is a draft. To translate a version before it goes into force, a compliance editor first locks it for translation. The version becomes pending: its document, wording and summary stop changing, and in every other respect it is still a draft, with no number, no standing, nobody asked to agree to it, and nothing a visitor can reach. A translation put live on a pending version goes live when the version is published, so a version and its translations can launch on the same day. A published version can be translated later. A pending version can be returned to draft, which sends its translations back to draft so they are checked again, or discarded with them. A translation is one row per wording (`Translation`). Once a wording has been put live it never changes. A correction is a new wording that replaces it, and every earlier wording is kept with the times it was live, because a person may have read it when they agreed. The version itself never changes: its own wording is in the site's main language, it is what every acceptance points at, and it governs. Putting a translation live is a permission of its own, separate from publishing a version. The admin shows which offered languages each version is translated into. A developer locks, translates and corrects from code with the same rules, and the package sends a signal after each change of state. What a reader is served is issue https://github.com/django-mvp/django-mvp-compliance/issues/156: until it is built, a live translation is held and listed in the admin and shown nowhere else.

## User stories

### US-1 — A compliance editor locks a draft for translation — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a draft and an account holding `publish_version`, **When** the draft's page in the admin is opened, **Then** it offers **Lock for translation**, and an account without `publish_version` is offered no such control and is refused the lock page.
2. **Given** that control, **When** it is followed, **Then** a confirmation page shows the version's rendered wording and says what locking does, and nothing changes until the page is posted.
3. **Given** the confirmation page, **When** it is posted, **Then** the version is pending, its page is read-only, and it has no number, no publication time, no stored HTML and no publisher.
4. **Given** a version that is not a draft, a draft that renders to nothing, or a draft that says exactly what the version in force says, **When** locking it is attempted, **Then** it is refused, the refusal is shown on the page as a message, and nothing is written.
5. **Given** a pending version, **When** its page is opened, **Then** it offers **Publish** and **Return to draft** to an account holding `publish_version`, and no editable form and no **Lock for translation**.

### US-2 — A compliance editor returns a pending version to draft — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a pending version and an account holding `publish_version`, **When** **Return to draft** is followed, **Then** a confirmation page says every translation put live goes back to a draft, and nothing changes until it is posted.
2. **Given** that page, **When** it is posted, **Then** the version is a draft again and its wording can be edited.
3. **Given** a pending version with translations put live, **When** it is returned to draft, **Then** each of them is a draft again with its wording and summary kept, and no longer records when it was put live or by whom.
4. **Given** a version that is not pending, **When** returning it to draft is attempted, **Then** it is refused, and no translation changes.
5. **Given** an account without `publish_version`, **When** it asks for the return page, **Then** it is refused.

### US-3 — A compliance editor discards a pending version and its translations — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a pending version and an account holding `delete_version`, **When** the version is deleted in the admin, **Then** it is removed, as a draft is, and every translation of it is removed with it, including those put live.
2. **Given** that account, **When** it holds no permission on translations, **Then** the discard is still allowed, because discarding is the version's own permission.
3. **Given** a document with a pending version and a draft, **When** the draft is published, **Then** the pending version stays pending, to be published after it or discarded.

### US-4 — A compliance editor publishes a pending version, and its translations go live with it — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a pending version, **When** it is published through the admin's publish page, **Then** it is published exactly as a draft is, by the same action and the same permission, and supersedes the version in force.
2. **Given** a pending version with a translation put live, **When** the version is published, **Then** the translation is live from that moment, with no second action.
3. **Given** a pending version that says exactly what the version in force says, **When** it is published, **Then** it is refused, as for a draft.
4. **Given** a version with live translations, **When** it is read, **Then** its wording, summary, number, stored HTML, publication date and publisher are exactly as before any translation existed, and no acceptance of it has changed.

### US-5 — A visitor never meets a version locked for translation — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a document whose only version is pending, **When** anybody opens its address, with or without `?version=`, **Then** the page is not found, and the document is absent from the list of documents beside every page.
2. **Given** a document with a version in force and a pending version, **When** its page is opened, **Then** it shows the version in force, and the pending version is not in the version switcher and not offered for comparison.
3. **Given** a signed-in person and a document whose only version is pending, **When** they are asked to agree, **Then** the document is not put to them, and a submission naming the pending version records nothing.
4. **Given** a notice whose only version is pending, **When** its address is opened, **Then** the page is not found.

### US-6 — A translator writes a translation of a pending or published version — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

A translator is an account holding the permissions on translations and `view_version`, and often not `publish_version`.

**Acceptance scenarios**

1. **Given** a pending or published version and a language the site offers other than its main one, **When** the translator follows **Add** on that language's row of the version's page, **Then** the add page says which version and language it is for, and the saved translation is a draft that only people with access to the admin's translations can see.
2. **Given** the add page, **When** it is read, **Then** it offers the wording with the same Markdown editor as a version, and a summary field only when the version has a summary to translate.
3. **Given** a draft version, **When** a translation of it is attempted, through the admin or otherwise, **Then** it is refused, and a version's page lists no translations while it is a draft.
4. **Given** the site's main language, or a language the site does not offer, **When** a translation in it is attempted, **Then** it is refused.
5. **Given** a draft translation, **When** its wording is edited and saved, **Then** the change is kept, and the draft can be deleted.
6. **Given** a notice, **When** its version is translated, **Then** it is translated exactly as a document people agree to.
7. **Given** a superseded version, **When** a translation of it is written, **Then** it is allowed, because a person who accepted it may still read it.
8. **Given** a document whose version in force has translations, **When** its next version is published, **Then** the new version has no translations, and nothing is carried over.

### US-7 — A translator previews a translation and puts it live — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a draft translation, **When** it is previewed, **Then** it is shown as it will be served, from the same rendering a version goes through at publication.
2. **Given** a draft translation and an account holding `publish_translation`, **When** **Put live** is followed, **Then** a confirmation page shows the wording and says it cannot be changed once live, and nothing changes until it is posted.
3. **Given** that page, **When** it is posted, **Then** the wording is rendered and stored at that moment, it is the current wording for its version and language, it records the account that put it live, and the stored wording is what is served from then on.
4. **Given** a translation put live on a published version, **When** it is read, **Then** it is live at once, and one put live on a pending version is not live until the version is published.
5. **Given** a wording whose language the site no longer offers, a wording that renders to nothing, one with a summary the version lacks, or one that says exactly what the current wording says, **When** it is put live, **Then** it is refused, the refusal is shown as a message, and nothing is written.
6. **Given** an account without `publish_translation`, **When** it asks for the put-live page, **Then** it is refused, whatever other permission it holds.
7. **Given** a translation put live, **When** its page is opened, **Then** it shows its status, when it went live, who put it live, its wording and the stored HTML a reader is served, with no editable form and no delete control.
8. **Given** a wording put live whose account is later removed, **When** it is read, **Then** it says "Account removed", as a version's publisher does, and one put live with nobody named says "Unknown publisher".

### US-8 — A translator corrects a live translation, and the earlier wording is kept — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a language with a current wording, **When** the translator follows **Correct** on its row, **Then** the add page is titled as a correction and starts from the current wording and summary.
2. **Given** a version that already has a translation in a language, **When** a wording in that language is added, **Then** it is a correction of that translation, never a second translation.
3. **Given** a correction, **When** it is put live, **Then** it is the current wording from that moment, and the wording it replaced is kept unchanged as superseded, readable in full, with when it went live, when it was replaced and who put it live.
4. **Given** a language with only a draft, **When** the version's page is read, **Then** the row links to that draft and offers no way to start another.
5. **Given** two corrections of one translation written at once, **When** both are saved, **Then** both are kept, the one put live later is the current wording, and neither is lost.

### US-9 — A compliance editor sees which languages a version is translated into — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a pending or published version on a site that offers languages, **When** its page is opened, **Then** **Translations** lists one row for each offered language, with a link to its translation and its status, or a way to add one.
2. **Given** the versions list, **When** **Missing a translation** is chosen, for one language or any, **Then** it narrows to the pending and published versions with no current translation in it, and never lists a draft.
3. **Given** a site that has not set `LANGUAGES`, or offers only its main language, **When** the admin is used, **Then** neither the list nor the filter appears, and locking for translation is still offered.
4. **Given** a translation in a language the site no longer offers, or in the main language after it changed, **When** the version's page is opened, **Then** the translation is kept and listed, after the offered languages, with a link to it and no way to add to or correct it.

### US-10 — A member of staff grants translating separately from publishing — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** an account holding `view_version`, the permissions on translations and `publish_translation`, and not `publish_version`, **When** it uses the admin, **Then** it can write, preview, put live and correct translations.
2. **Given** that account, **When** it tries to lock, return, publish, edit or discard a version, **Then** each is refused.
3. **Given** an account holding `publish_version` and not `publish_translation`, **When** it tries to put a translation live, **Then** it is refused.

### US-11 — A developer chooses the languages a version can be translated into — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a project that sets `LANGUAGES` and `LANGUAGE_CODE`, **When** the offered languages are read, **Then** they are every language in `LANGUAGES` except the main one, each with the name the site gave it.
2. **Given** a main language with a region, such as `en-us`, **When** the offered languages are read, **Then** it is resolved against `LANGUAGES`, so `en` is the one left out, and a main language the site does not list leaves every listed language offered.
3. **Given** a project that has not set `LANGUAGES`, **When** the offered languages are read, **Then** there are none, though Django's own default lists every language it ships.
4. **Given** a change to `LANGUAGES`, **When** the next request reads the offered languages, **Then** the change applies, and no migration is made.

### US-12 — A developer locks a version and adds and corrects translations from code — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a draft, **When** `lock_for_translation(by=user)` and later `return_to_draft(by=user)` are called, **Then** the results are those of the admin's pages, and both refuse with `PublishError` what the admin refuses.
2. **Given** a pending or published version, **When** a developer creates a `Translation` in an offered language and calls `publish()`, **Then** the result is the same as doing it in the admin, with nobody named as having put it live unless `publisher=` names an account.
3. **Given** a live translation, **When** a developer creates another `Translation` for the same version and language and puts it live, **Then** the earlier wording is kept exactly as when it is corrected in the admin.
4. **Given** a translation created for a draft version, in the main language or in a language the site does not offer, **When** it is saved, **Then** `TranslationError` is raised and nothing is written.
5. **Given** a call to `publish()` that the admin would refuse, **When** it is made from code, **Then** `PublishError` is raised and nothing is written.
6. **Given** a developer reading the documentation, **When** they look for how to translate a version, **Then** it explains what a translation is, what governs, locking a version for translation, adding and correcting a translation in the admin and from code, every signal and when it is sent, and the permissions involved.

### US-13 — A developer cannot change a pending version's wording, or change or delete a wording that has been live — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a pending version, **When** its document, wording or summary is changed through `save()`, `update()` or `bulk_update()`, **Then** `PublishedVersionError` is raised and nothing is written, and a version saved with nothing frozen changed is allowed.
2. **Given** a pending version, **When** the same change is attempted from a historical `Version` model in a migration, **Then** it is refused the same way.
3. **Given** a wording that has been put live, current or superseded, and whether or not its version is published yet, **When** any of its fields but its standing is changed through `save()`, `update()` or an upsert through `bulk_create()`, **Then** `PublishedTranslationError` is raised and nothing is written.
4. **Given** that wording, **When** it is deleted, one instance or through a queryset, **Then** `PublishedTranslationError` is raised, and a draft wording deletes normally.
5. **Given** that wording, **When** the same change or deletion is attempted from a historical `Translation` model in a migration, **Then** it is refused the same way.
6. **Given** a pending version with a wording put live, **When** the version is returned to draft, **Then** that is the one change the wording undergoes, and it is allowed.
7. **Given** a published version with translations, **When** it is deleted, **Then** it is refused, and its translations stay.
8. **Given** two current wordings for one version and language, or a draft carrying stored HTML, or a wording put live with none, **When** it is written, **Then** the database refuses it.

### US-14 — A developer reads a version's translations and their history — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** current wordings of pending and published versions, **When** `Translation.objects.live()` is read, **Then** only the current wordings of published versions come back.
2. **Given** a wording, **When** `live_since` is read, **Then** it is the later of the moment it was put live and the moment its version was published, and nothing for a draft, for a wording of a version not yet published, or for one replaced before its version was published.
3. **Given** a translation corrected several times, **When** `Translation.objects.with_replaced_at()` is read, **Then** each wording carries the moment the next one replaced it, the current one carries none, and every row is read in one query.
4. **Given** pending, published and draft versions, **When** `missing_translation()` is read with a language or with none, **Then** it returns the pending and published versions lacking a current wording in that language or in any offered one, never a draft, nothing when the site offers no language, and reads in one query.
5. **Given** a translation, **When** `language_name` and `is_offered` are read, **Then** they name the language as the site labels it, else as Django does, else by its code, and say whether the site still offers it.

### US-15 — A developer hears of every change of state — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a receiver connected to `version_pending`, **When** a draft is locked for translation, **Then** it runs once, after the lock commits, with the version and the account that locked it or `None`.
2. **Given** receivers connected to `version_returned_to_draft` and `translation_returned_to_draft`, **When** a pending version is returned to draft, **Then** the second runs once for each wording put live that went back to draft, before the first runs once, each with the account that returned it or `None`, and a wording that was already a draft is not announced.
3. **Given** a receiver connected to `translation_published`, **When** a wording is put live, **Then** it runs once, after the commit, with the wording, the account that put it live or `None`, and the wording it replaced, already superseded, or `None` for a language's first.
4. **Given** any of these changes refused, or inside a transaction that is rolled back, **When** it ends, **Then** no signal is sent.
5. **Given** a receiver that raises, **When** the change it is told about has committed, **Then** the change stands, the error is logged and the other receivers still run.
6. **Given** a change made through the admin, **When** its signal is sent, **Then** it names the signed-in account.
7. **Given** a receiver of `version_pending` that adds a translation and puts it live, **When** the version is locked and later published, **Then** the translation goes live with the version.

### US-16 — A compliance editor is told a translation is in a language the site no longer offers — **delivered**

Delivered in https://github.com/django-mvp/django-mvp-compliance/pull/266

Issue: https://github.com/django-mvp/django-mvp-compliance/issues/237

**Acceptance scenarios**

1. **Given** a translation in a language the site no longer lists in `LANGUAGES`, **When** its version's page is opened, **Then** its row says in words that the site no longer offers the language.
2. **Given** a translation in the language that has since become the site's main language, **When** its version's page is opened, **Then** its row says in words that the language is now the main one.
3. **Given** either translation, **When** its own page is opened, **Then** it says the same.

## Behaviour

### The pending state

A version is a draft, pending, current or superseded (FS-001). A pending version is a draft locked for translation. Its `document`, `markdown` and `summary` (`PENDING_FROZEN_FIELDS`) are refused a change by `Version.save()` and `VersionQuerySet.update()`, which `bulk_update()` goes through, and by the historical model in a migration, because `VersionManager.use_in_migrations` is set. In every other respect it is a draft (`Version.UNPUBLISHED`): no number, no publication time, no stored HTML, no publisher, and it can be deleted. `published()`, `is_published`, `current()` and `Document.objects.in_force()` never count it, so nothing a visitor reaches shows it, nothing is outstanding because of it, an acceptance of it is refused, it is not a replacement in `with_replaced_at()`, and it does not fix a document's slug. `VersionQuerySet.pending()` finds pending versions.

### Locking, returning and publishing

`Version.lock_for_translation(by=None)` refuses with `PublishError`, before anything is written, a version that is not a draft, a draft that renders to nothing, and, under a row lock on the document, a draft whose stored row is no longer a draft or differs from the instance, and one that says exactly what the version in force says (`same_wording`). It renders and stores nothing. `Version.return_to_draft(by=None)` refuses anything not pending. Under row locks on the document and then the version, it sends every wording of the version that is not a draft back to draft through `Translation._base_manager`, keeping its `markdown` and `summary` and clearing its stored HTML, when it went live and who put it live, then makes the version a draft. That is the one sanctioned change to a wording that has been put live. `Version.publish()` takes a draft or a pending version alike (FS-001). The admin offers each on the version's page behind `publish_version`, through a confirmation page that acts only on POST (`VersionAdmin.lock_view`, `return_to_draft_view`, both through `confirm_view`), and reports a refusal as a message.

### Discarding

A pending version is deleted as a draft is, and its translations go with it through the foreign key's cascade (`Translation.version`, `on_delete=CASCADE`), which does not pass through `TranslationQuerySet.delete()`. That is reachable only for an unpublished version, because a published one cannot be deleted (FS-001). In the admin, `VersionAdmin.get_deleted_objects` leaves translations out of the permissions a discard needs, so `delete_version` alone discards a pending version with its translations.

### The languages offered

`offered_languages()` returns a `(code, name)` pair for each language in the site's `LANGUAGES` except the main language, `main_language()`, which is `LANGUAGE_CODE` resolved with `get_supported_language_variant`, or as written when nothing matches. It is read when called, never at import, and is empty while the project has not overridden `LANGUAGES`. `language_name()` names a code by the site's label, then Django's name, then the code itself. `Translation.language` is a plain code with no `choices`, so changing `LANGUAGES` makes no migration. Every refusal of a language reads the offered languages at that moment.

### A translation and its wordings

`Translation` holds one wording of one version in one language: `version`, `language`, `markdown`, an optional plain-text `summary`, `html`, `status` (`Translation.Status`: draft, current, superseded), `published_at` ("put live at"), `publisher` and `publisher_subject`. The rows for a version and a language are its translation into that language. At most one is current, held by the partial unique constraint `one_current_translation_per_language`, and the check constraint `translation_status_agrees_with_its_publication` refuses a draft with stored HTML, put-live time or publisher, and a wording put live without HTML or time. Any number of drafts may exist for one language, and each is a correction in waiting. `Translation.save()` refuses with `TranslationError`, through `refuse_if_untranslatable()`, a new wording, or one moved to another version or language, whose version is a draft, whose language is the main one or whose language the site does not offer. A version holds no translation of the version it replaced.

### Putting a wording live

`Translation.publish(publisher=None)` refuses with `PublishError`, before anything is written, a wording that is not a draft, whose language is no longer offered, whose version is a draft, that has a summary the version lacks, or that renders to nothing. It refuses an unsaved account with `RecordError`. Under a row lock on the version it checks again that the stored wording is a draft and the version not a draft, refuses a wording whose `markdown` and `summary` both say what the current wording says, supersedes the current wording, renders the HTML through `get_renderer()`, sanitised exactly as a version's is, and records the time, the account and its primary key as text (`Acceptance.subject_of()`). The HTML is never rendered again. A translation is live when it is current and its version is current or superseded (`TranslationQuerySet.live()`). Nothing stores that, so a wording put live on a pending version goes live when the version is published, with no hook on `Version.publish()`. `live_since` gives when a reader could first have been served it. `publisher_display` is `None` for a draft, the account's string, "Account removed" or "Unknown publisher", as for a version.

### Freezing

A wording is frozen from the moment it is put live, whatever its version's status. `TRANSLATION_FROZEN_FIELDS` (`version`, `language`, `markdown`, `summary`, `html`, `published_at`, `publisher`, `publisher_subject`) never change on a row that is not a draft. Only its standing moves, from current to superseded. `Translation.save()` compares against the stored row, `TranslationQuerySet.update()` and `bulk_create(update_conflicts=True)` refuse to touch a frozen field of such a row, and `Translation.delete()` and `TranslationQuerySet.delete()` refuse to delete one, each with `PublishedTranslationError`. `TranslationManager.use_in_migrations` gives a historical model in a migration the queryset guards. The guard names `Translation` directly rather than sharing an abstract base with `Version`. Removing the account that put a wording live clears `publisher` through the plain base manager and keeps `publisher_subject`.

### The translation admin

`TranslationAdmin` adds a wording only from a pending or published version and an offered language named on the address (`has_add_permission`, `version_from`), through `TranslationForm`, whose `version` and `language` are hidden on the add page and absent on a draft's page, whose language choices are read when the form is built, and which drops `summary` when the version has none. A correction starts from the current wording (`get_changeform_initial_data`, `current_wording`) and is titled "Correct a translation". A draft has **Preview** (`preview_view`) and, behind `publish_translation` alone, **Put live** (`publish_view`), a confirmation page acting on POST. A wording that is not a draft has no change or delete permission, so Django serves its read-only page, which shows its status, **Live since**, **Put live by**, its wording and **Wording a reader is served**, the stored HTML. The list shows version, language, status, when it went live and who put it live, filters by language and status, searches by document name, and reads in a fixed number of queries.

### Coverage

A pending or published version's page in `VersionAdmin` lists **Translations** (`translation_list`) when the site offers a language or the version has a translation, one row per offered language with a link to its current wording or latest draft and its status, and **Add** or **Correct**. A language with only a draft links to the draft and offers no second one. A wording in a language no longer offered, or in what became the main language, is listed after the offered ones with no add or correct link and a `data-translation-kept` attribute; nothing on the page says in words why (US-16). `MissingTranslationFilter` (**Missing a translation**) narrows the versions list through `VersionQuerySet.missing_translation()`, for one language or any, and is hidden when no language is offered.

### Permissions

`Translation.Meta.permissions` adds `publish_translation` ("Can put a translation live"), checked by `TranslationAdmin.publish_view` and by nothing else. Writing and reading drafts use Django's `add_translation`, `change_translation` and `view_translation`, and a translator needs `view_version` to reach a version's page. Locking and returning a version need `publish_version`, because each decides what the version may come to say. None of the translation permissions lets an account lock, return, publish, edit or discard a version.

### Signals

`mvp_compliance.signals` defines `version_pending` (`version`, `by`) and `version_returned_to_draft` (`version`, `by`), sent by `Version`, and `translation_published` (`translation`, `publisher`, `replaced`) and `translation_returned_to_draft` (`translation`, `by`), sent by `Translation`. Each is registered with `transaction.on_commit()` as the last step of the change and sent with `send_robust`, as `version_published` is (FS-006). The admin passes the signed-in account. `translation_published` is not sent again when the pending version a wording was put live on is published.

### What a reader is served

Nothing a visitor or signed-in person sees uses a translation yet. The document's page, the agree page, the comparison, the email to the site's users, a person's copy of their data and the staff answer about a person read the version only. A translation is never presented as the text that governs or the text an acceptance points at. Every string the feature adds is translatable, the package ships an English catalog only, and no string says a site is compliant.

## Decisions

Full reasoning, rejected alternatives and history: [decisions.md](decisions.md). Research: [research.md](research.md). The maintainer's planning note: [planning-notes.md](planning-notes.md).

- **A version is locked for translation before it is published, never translated as a draft** (ADR 0031). Locking and returning take `publish_version`, because locking fixes the wording.
- **A translation keeps every wording it has had** (ADR 0032): one row per wording, a correction is a new row, and a wording added in a language that already has one is a correction of it.
- **Live is derived from the wording's standing and the version's**, never stored, so a translation put live on a pending version launches with it.
- **A wording is frozen from the moment it is put live**, whatever its version's status. Returning a pending version to draft is the one change allowed.
- **django-modeltranslation and django-parler are not used**: both keep one editable wording per language (`docs/explanation/why-translations-are-not-built-on-a-translation-package.md`).
- **No language is offered until the project sets `LANGUAGES`.**
- **`Translation` has its own guard**, because Django leaves abstract bases out of the models it builds for migrations.
- **Discarding a version takes its translations under the version's own permission.**
- **A signal is sent after each change of state commits**, on the pattern of ADR 0016.
- **Putting a translation live is a permission of its own**, separate from publishing a version.

## Out of scope

- Serving a translation to a reader on the document's page and the agree page, telling them they are reading one, and recording which translation was on screen when a person agreed: issue https://github.com/django-mvp/django-mvp-compliance/issues/156 (roadmap R7), no spec yet.
- The version model, publishing, numbering, the publisher and immutability of a version: FS-001.
- Writing, previewing and publishing a version in the admin, and the documents and versions lists: FS-002.
- The document's page and the version switcher: FS-004. Comparing versions: FS-005. Comparing two translations, or a translation with its version: not part of the package.
- `version_published` and the emails announcing a publication, which carry no translation: FS-006.
- Acceptances and what is outstanding: FS-007. The agree page: FS-008.
- A person's copy of their data (FS-012) and the staff answer about a person (FS-010), which list no translation.
- Replacing the translation admin's templates: FS-014.
- A list of languages shipped by the package, and machine translation: not part of the package. A translation written by a project's own code is the project's.

## Code

- `mvp_compliance/models.py` (`PENDING_FROZEN_FIELDS`, `TRANSLATION_FROZEN_FIELDS`, `main_language`, `language_name`, `offered_languages`, `same_wording`; `Version.Status.PENDING`, `Version.UNPUBLISHED`, `Version.lock_for_translation`, `Version.return_to_draft`, `Version.pending_frozen_attnames`, `Version.pending_frozen_field_keys`, `Version.refuse_if_published_wording_changed`; `VersionQuerySet.update`, `pending`, `missing_translation`, and `VersionManager`'s forwarders; `TranslationQuerySet` (`frozen`, `update`, `delete`, `bulk_create`, `live`, `with_replaced_at`), `TranslationManager`; `Translation`, `Translation.Status`, `Translation.publish`, `save`, `delete`, `stored_row`, `row_is_frozen`, `refuse_if_live_wording_changed`, `refuse_if_untranslatable`, `language_name`, `is_offered`, `publisher_display`, `live_since`, `frozen_fields`, `frozen_field_keys`; the permission `publish_translation`, the index `translation_history_idx` and the constraints `one_current_translation_per_language`, `translation_status_agrees_with_its_publication`)
- `mvp_compliance/admin.py` (`MissingTranslationFilter`; `VersionAdmin.get_fields`, `translation_list`, `translation_row`, `get_deleted_objects`, `has_change_permission`, `confirm_view`, `lock_view`, `return_to_draft_view`, URL names `admin:mvp_compliance_version_lock`, `admin:mvp_compliance_version_return_to_draft`; `TranslationAdmin` and its `get_fields`, `has_add_permission`, `has_change_permission`, `has_delete_permission`, `version_from`, `get_changeform_initial_data`, `current_wording`, `render_change_form`, `output_for`, `row_page`, `preview_view`, `publish_view`, URL names `admin:mvp_compliance_translation_preview`, `admin:mvp_compliance_translation_publish`)
- `mvp_compliance/forms.py` (`TranslationForm`)
- `mvp_compliance/signals.py` (`version_pending`, `version_returned_to_draft`, `translation_published`, `translation_returned_to_draft`)
- `mvp_compliance/exceptions.py` (`TranslationError`, `PublishedTranslationError`, `PublishError`)
- Templates: `admin/mvp_compliance/version/change_form.html`, `version/lock_confirmation.html`, `version/return_to_draft_confirmation.html`, `admin/mvp_compliance/translation/change_form.html`, `translation/preview.html`, `translation/publish_confirmation.html`
- `demo/settings.py` (`LANGUAGES`), `demo/management/commands/seed_demo.py` (the translator account, `make_translations`)
- Docs: `docs/authoring.md` ("Locking a version for translation", "Translating a version", "Who can do what"), `docs/models.md` ("The pending state", "`Translation`"), `docs/announcing.md` ("Every signal"), `docs/explanation/why-translations-are-not-built-on-a-translation-package.md`, `CONTEXT.md` (**Pending**, **Translation**, **Live**), and `docs/adr/0031-a-version-can-be-locked-for-translation-before-it-is-published.md`, `0032-a-translation-keeps-every-wording-it-has-had.md`
