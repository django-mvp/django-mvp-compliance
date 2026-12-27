# FS-001: Documents and their versions

**Serves**: G1 (A legal document is reworded and published without touching the repository or waiting for a deploy), G2 (What a person agreed to can be produced later, exactly as they saw it), G6 (The documents a site actually needs are handled the same way: privacy policy, terms, user agreements, cookie policy)

A developer holds a site's legal documents in the database as `Document` rows, each with any number of `Version` rows underneath it. A document has a lasting identity, a unique name and a slug for its address, and no wording of its own. Every word lives in one of its versions. A version starts as a draft that can be edited and discarded freely. `Version.publish()` puts it in force at once, supersedes the version that was in force, numbers it by year, records who published it, and stores the HTML a reader is served, rendered once through a sanitising renderer the project can replace with `MVP_COMPLIANCE_RENDERER`. From then on nothing the version carries can change, by any route the package offers, and neither it nor its document can be deleted. A correction of any size is the next version. Every version ever published stays retrievable. A document is either one people agree to or a notice, which is published and read like any other but never agreed to. The slug is fixed once a version is published, or from the start for a document the project declares in `MVP_COMPLIANCE_DOCUMENTS`, which migrating creates in every environment. The package refuses a breach of these rules with exceptions of its own, never with `ValidationError`. The admin screens where a version is written and published are FS-002, and locking a version for translation is FS-003.

## User stories

### US-1 — A developer keeps several documents side by side, each with its own versions — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** an empty site, **When** three documents are created with distinct names and slugs, **Then** all three exist side by side and each has no versions.
2. **Given** a document, **When** versions are added to it one after another, **Then** each belongs to that document alone.
3. **Given** two documents each holding versions, **When** a version is added to or published for one of them, **Then** the other document's versions are unchanged.
4. **Given** a document, **When** its fields are read, **Then** it holds a name, a slug, a kind and its enforcement, and no wording, because wording belongs to versions.
5. **Given** a document, **When** a second document is created with the same name, **Then** it is refused.

### US-2 — A developer publishes a draft, and exactly one version is in force — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a newly created version, **When** it is read, **Then** it is a draft, with no standing, no number, no publication time and no stored HTML, and it is not the version in force.
2. **Given** a draft, **When** its wording is changed and saved, **Then** the change is kept.
3. **Given** a draft, **When** it is deleted, **Then** it is gone, and a document whose only draft is discarded is back in the state of a newly created one.
4. **Given** a document with no published version, **When** its first draft is published, **Then** that version is the one in force, it was published at that moment, and the document has no superseded versions.
5. **Given** a document with a version in force, **When** a second version is published, **Then** the second is in force and the first is superseded.
6. **Given** a document with a version in force, **When** it is asked which version is in force, **Then** exactly one version answers, and the database refuses a second row in force for the same document.
7. **Given** two publications attempted against the same document at the same moment, **When** both complete, **Then** the document still has exactly one version in force.
8. **Given** a version that is already published, **When** publishing it is attempted again, **Then** it is refused with `PublishError` and nothing about the document changes.
9. **Given** a draft another process has published since it was read, or an instance whose wording differs from the stored row, **When** it is published, **Then** it is refused with `PublishError` and nothing is written.
10. **Given** a draft whose Markdown renders to nothing once whitespace is stripped, **When** it is published, **Then** it is refused with `PublishError` and it stays a draft.
11. **Given** the package, **When** a way to return a published version to draft or to make a superseded version current again is looked for, **Then** there is none: no `unpublish`, `revert`, `rollback`, `restore` or `make_current`.

### US-3 — A developer cannot change or delete what has been published — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a published version, **When** its wording is changed and saved, **Then** `PublishedVersionError` is raised and the stored wording is unchanged.
2. **Given** a published version, **When** its wording, summary or stored HTML is changed through `update()` or `bulk_update()`, or saved from an instance built with its primary key, **Then** it is refused the same way.
3. **Given** a published version, **When** the same change is attempted from a historical `Version` model inside a migration, **Then** it is refused the same way, because the manager is declared for use in migrations, and no migration the package ships runs Python or SQL of its own.
4. **Given** a published version, **When** it is superseded by a later publication, **Then** its wording and stored HTML are unchanged, because only its standing moved.
5. **Given** a published version, **When** it is deleted, one instance or through a queryset, **Then** `PublishedVersionError` is raised and the version stays.
6. **Given** a document holding any version, draft or published, **When** the document is deleted, **Then** `ProtectedError` is raised and the document stays, and a document holding no version deletes normally.
7. **Given** a published version whose wording contains an error, **When** the error is corrected, **Then** the correction is a new version and the erroneous one is still readable.
8. **Given** `PublishError` or `PublishedVersionError`, **When** a caller catches `ValidationError`, **Then** neither is caught, because neither subclasses it.

### US-4 — A developer gets the HTML stored at publication, from a renderer they can replace — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a draft holding Markdown, **When** it is published, **Then** the HTML a reader will be served is rendered at that moment and stored beside the Markdown.
2. **Given** a published version, **When** its stored HTML is read at any later time, **Then** it is what was stored at publication.
3. **Given** a published version, **When** `MVP_COMPLIANCE_RENDERER` is changed to name another renderer, **Then** its stored HTML does not change.
4. **Given** Markdown holding a `<script>`, `<style>` or `<iframe>`, a `javascript:` link or a `target` attribute, **When** it is rendered, **Then** none of it is in the output, while headings, paragraphs, lists, emphasis, links, blockquotes, code and tables survive.
5. **Given** Markdown holding Unicode direction controls or zero-width characters, **When** it is rendered, **Then** they are not in the output.
6. **Given** no `MVP_COMPLIANCE_RENDERER`, **When** the renderer is resolved, **Then** it is `MarkdownRenderer`, and a dotted path in the setting resolves to the class it names.
7. **Given** a draft, **When** it is read before publication, **Then** it has no stored HTML, and the database refuses a draft that has some or a published version that has none.

### US-5 — A developer reads the version in force, one version, or a document's published history — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a document with several published versions and drafts, **When** `document.versions.published()` is read, **Then** every version it has published comes back in the order they were published, and no draft or pending version.
2. **Given** a superseded version, **When** it is read, **Then** its wording and stored HTML are what they were at publication.
3. **Given** a document with a version in force, **When** `document.current` is read, **Then** the version most recently published comes back.
4. **Given** a document with no published version, **When** `document.current` is read, **Then** it is `None`, a normal answer and not an error.
5. **Given** a document's published versions, **When** one is asked for by its number, **Then** that version comes back.
6. **Given** documents with a version in force, documents with only drafts and documents with none, **When** `Document.objects.in_force()` is read, **Then** only the first come back, each carrying its version in force, and never a superseded one.
7. **Given** a document's published versions, **When** `with_replaced_at()` is read, **Then** each carries the moment the next published version took over, the version in force carries none, a draft never counts as a replacement, and every version is read in one query.
8. **Given** four documents publishing versions in turn, **When** each is read, **Then** each reports only its own versions and its own version in force.

### US-6 — A developer reads a version's number, given when it is published — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a draft, **When** its number is read, **Then** it has none.
2. **Given** a document whose first and second versions are published in 2026, **When** their numbers are read, **Then** they are `2026.1` and `2026.2`.
3. **Given** drafts that are discarded or never published, **When** the next version is published, **Then** its number follows the last published one, with no gap.
4. **Given** a document that published versions in 2026, **When** its first version of 2027 is published, **Then** its number is `2027.1`.
5. **Given** a site whose time zone has already reached a new year when UTC has not, **When** a version is published, **Then** it is numbered in the site's year, and a site without time zones numbers by its own clock.
6. **Given** two documents, **When** each publishes its first version in a year, **Then** each is numbered `.1`, because numbers are counted per document.
7. **Given** a published version, **When** another row with its document and number is inserted, **Then** the database refuses it, and it refuses a draft carrying a number and a published version lacking one.
8. **Given** a document's versions, **When** they are read without an order of the caller's own, **Then** they come back in the order they were published, drafts last.

### US-7 — A developer reads who published a version — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a draft, **When** it is published naming an account, from code or through the admin (FS-002), **Then** the version records that account as its publisher and the account's primary key as text.
2. **Given** a published version, **When** its publisher or that text is changed through `save()` or `update()`, **Then** it is refused with `PublishedVersionError`, as for its wording.
3. **Given** a draft, **When** it is published from code naming nobody, **Then** it publishes, records no publisher, and says "Unknown publisher".
4. **Given** a version published before publishers were recorded, **When** who published it is read, **Then** it says "Unknown publisher" and names nobody.
5. **Given** a version whose publisher's account is removed, **When** the removal runs, **Then** it succeeds, the version is otherwise unchanged, keeps the account's primary key as text, and says "Account removed" without showing it.
6. **Given** an account that published nothing, **When** it is removed, **Then** no version is touched.
7. **Given** a draft, **When** it is read, **Then** it has no publisher and `publisher_display` is `None`, and the database refuses a draft that names one.
8. **Given** an account that has not been saved, **When** a draft is published naming it, **Then** it is refused before anything about the draft changes.

### US-8 — A developer makes a document a notice, or one people agree to — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a document created without a kind, **When** its kind is read, **Then** it is a document people agree to, `Document.Kind.AGREED`.
2. **Given** a document created as `Document.Kind.NOTICE`, **When** it is read back, **Then** it is a notice.
3. **Given** a document with published versions and recorded acceptances, **When** its kind is changed in either direction through `save()` or `update()`, **Then** the change is saved and every version and acceptance is as it was. What that does to what is outstanding is FS-007's.
4. **Given** a notice, **When** a version of it is published, **Then** it is numbered, put in force, superseded later and frozen like any other document's version.

### US-9 — A visitor reads a notice like any other document — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a notice with a version in force, **When** a visitor, signed in or not, opens its address, **Then** the page shows that version's stored HTML with its number and the date it came into force.
2. **Given** a notice with several published versions, **When** its page is opened with `?version=` and the number of an earlier one, **Then** that version's stored HTML is shown and the later one's is not.
3. **Given** a signed-in person who accepted a document's version before the document was made a notice, **When** they open any of its pages, **Then** none says they agreed to it.
4. **Given** a site with notices and documents people agree to, **When** a document's page is opened, **Then** the list of documents beside the wording names both kinds.
5. **Given** a notice with only a draft, **When** its address is opened, **Then** it is not found, as for any other document.

### US-10 — A developer gives a document a slug that is fixed once a version is published — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a slug of lowercase letters and digits joined by single hyphens, **When** a document is validated with it, **Then** it is valid, and a slug with capitals, underscores or a leading, trailing or doubled hyphen is refused.
2. **Given** two documents, **When** the second is given the first's slug, **Then** it is refused.
3. **Given** a document with no published version, **When** its slug is changed, **Then** the change is saved.
4. **Given** a document with a published version, current or superseded, **When** its slug is changed through `save()`, `update()` or `bulk_update()`, **Then** `PublishedVersionError` is raised and the stored slug stays.
5. **Given** a document with a published version, **When** it is saved with the slug it already has, or with `update_fields` that leave the slug out, **Then** the save is allowed.
6. **Given** a document with a published version, **When** its name is changed, **Then** the change is saved, and its page and every `?version=` address keep working and show the new name.

### US-11 — A developer cannot give a document the address of one of the package's own pages — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a document whose slug is `agreed`, `agree`, `data`, `delete` or `deleted`, **When** it is validated, as a form or `full_clean()` does, **Then** the slug is refused with the code `reserved`, and the admin's add form refuses it the same way (FS-002).
2. **Given** a slug that only contains a reserved one, such as `agreed-terms`, **When** it is validated, **Then** it is valid.
3. **Given** a document created from code under a reserved slug, **When** that address is opened, **Then** the package's own page answers, never the document.

### US-12 — A developer declares the documents the site links to — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a project that declares a document in `MVP_COMPLIANCE_DOCUMENTS` whose slug no document has, **When** the database is migrated, **Then** a document exists with the declared slug and name, no version, and the kind and enforcement a document created with nothing chosen starts with.
2. **Given** that declared document with no version, **When** anyone opens its address, **Then** the page is not found, it is not among the documents in force and it is outstanding for nobody.
3. **Given** that declared document, **When** a version of it is published, **Then** its address shows that version.
4. **Given** a declared document that already exists, **When** the database is migrated again, **Then** its name, kind, enforcement and versions are unchanged and no other document is created.
5. **Given** a document created before any declaration, **When** a developer declares its slug and the database is migrated, **Then** that document becomes the declared one, unchanged.
6. **Given** a declared document renamed since it was created, **When** the declared name is changed and the database is migrated, **Then** the document keeps the name it was given.
7. **Given** a declared document, **When** its declaration is removed and the database is migrated, **Then** the document, its versions and its acceptances remain.
8. **Given** a test run of a project that declares documents, **When** the test database is set up, **Then** every declared document exists in it.
9. **Given** a declaration whose name another document already has under a different slug, **When** the database is migrated, **Then** `ImproperlyConfigured` names that declaration and the other document's slug, and that run creates no declared document.
10. **Given** a declaration whose slug or name a document may not have, such as a slug with capitals, a reserved slug, an empty name or a name with surrounding spaces, or two declarations giving one name, **When** the database is migrated, **Then** every faulty declaration is named in one refusal and that run creates no declared document.
11. **Given** a declaration whose name is the declared document's own, **When** the database is migrated, **Then** it is not a fault, and a fault in the declaration of a document that already exists is ignored.
12. **Given** a project that declares nothing, or declares an empty setting, **When** the database is migrated, **Then** no document is created and none is changed.
13. **Given** a project that keeps the package's tables on a database other than the default, **When** that database is migrated, **Then** the declared documents are created there, and a database the router does not migrate the package to gets none.

### US-13 — A developer cannot move a declared document's slug — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a declared document, with or without a version, **When** code changes its slug through `save()`, `update()` or `bulk_update()`, **Then** `DeclaredDocumentError` is raised and the slug stays as declared, and a queryset holding any declared document is refused whole.
2. **Given** a declared document, **When** its name, kind or enforcement is changed through `save()` or `update()`, **Then** the change is saved, and saving it with its own slug is allowed.
3. **Given** a declared document with a published version, **When** its slug is changed, **Then** `DeclaredDocumentError` is the refusal raised, before the published rule.
4. **Given** a document whose declaration has been removed and which has no published version, **When** its slug is changed, **Then** the change is allowed, and once it has a published version its slug is fixed as any undeclared document's is.

## Behaviour

### Documents

A document has a unique name of up to 100 characters, a unique slug, a kind and its enforcement, and no wording. Any number of documents exist side by side, and nothing in the code knows that one is a privacy policy and another a cookie policy. A document is never retired, and a document holding any version cannot be deleted: `Version.document` is `on_delete=PROTECT`, which Django's deletion collector enforces on every route, a queryset delete and a cascade from elsewhere included. A document created by mistake is deleted by discarding its drafts first. Enforcement, `enforced`, is on for a new document; what it does is FS-008's.

### A version's standing

A version is a draft, pending, current or superseded (`Version.Status`). A draft and a pending version are unpublished (`Version.UNPUBLISHED`): no number, no standing, no publication time, no stored HTML, no publisher, invisible to readers, and discardable. A draft's wording and summary can change freely; a pending version's cannot (FS-003). A current version is the one in force, and at most one per document is current, held by the partial unique constraint `one_current_version_per_document` and by a row lock on the document inside `publish()`. On MySQL and MariaDB, which omit partial indexes, the lock alone holds it (ADR 0005). `version.is_published` is true for current and superseded versions.

### Publishing

`version.publish(publisher=None)` refuses, with `PublishError` and before anything is written, a version that is not a draft or pending, one whose rendered output is empty once whitespace is stripped, one whose stored row is no longer unpublished or differs from the instance, and one that says exactly what the version in force says (why is FS-002's). Under the lock it supersedes the version in force, renders and stores the HTML, records the moment and the publisher, numbers the version and saves it, all in one transaction. It takes effect at once; nothing is scheduled. Once the transaction commits it sends `version_published` (FS-006). Publishing is one-way, and the package has no method that reverses it. A correction is a new version, and restoring earlier wording means publishing it again.

### Numbering

`publish()` numbers a version with the year of publication, read with `timezone.localdate()` on an aware time and the plain date otherwise, and its place among the document's versions published that year, counted under the lock: `2026.1`, `2026.2`, then `2027.1`. Nobody supplies a number. The constraint `unique_version_number_per_document` is the backstop, and a draft's number is null so that the constraint covers published numbers alone on every backend. Versions are ordered by `published_at`, drafts last, then by primary key.

### Immutability

A published version's `document`, `number`, `markdown`, `summary`, `html`, `published_at`, `publisher` and `publisher_subject` (`PUBLISHED_FROZEN_FIELDS`) never change, and only its status moves from current to superseded. `Version.save()` compares against the stored row, so an instance built with a published primary key is refused too. `VersionQuerySet.update()` refuses an update touching a frozen field while any row it reaches is published, comparing both field names and column names, so `document_id` is caught; `bulk_update()` goes through it. `VersionQuerySet.delete()` and `Version.delete()` refuse to delete a published version. `VersionManager.use_in_migrations` gives a historical model in a migration the same queryset guard. A data migration calling `save()` on a historical instance is the one route no guard reaches, and the package ships no migration that runs Python or SQL (ADR 0004). The one exception to the frozen fields is removing the publisher's account, which clears `publisher` through the plain base manager; `Version.Meta` sets no `base_manager_name`, because that would make removing an account raise.

### Rendering

The renderer is resolved by `get_renderer()` from `MVP_COMPLIANCE_RENDERER`, a dotted path to a class, defaulting to `MarkdownRenderer`. `MarkdownRenderer.render()` removes the characters in `discarded_characters`, renders Markdown with `extensions` (`extra`, `sane_lists`, `smarty`) and cleans the result with nh3 against `allowed_tags`, `allowed_attributes` and `allowed_url_schemes` (`http`, `https`, `mailto`), passing `link_rel=None`. `target` is not allowed, so no rendered link opens a new browsing context. A project changes the allow list by subclassing and pointing the setting at the subclass. Rendering happens once, at publication, and stored HTML is never rendered again.

### Retrieval

`document.current` is the version in force or `None`. `document.versions.published()` is the published history in order, and `drafts()`, `pending()`, `current()` and `missing_translation()` (FS-003) are forwarded by `VersionManager` to `Version.objects` and to `document.versions` explicitly, never through `Manager.from_queryset()` (ADR 0006). One version is `document.versions.get(number=...)`. `Document.objects.in_force()` is every document with a version in force, each carrying it prefetched on `current_versions`. `with_replaced_at()` annotates `replaced_at` in one query, and is what the pages read for the dates a version was in force (FS-004). `since_last_accepted_by()` is FS-008's.

### The publisher

`publish(publisher=user)` keeps the account on `Version.publisher` and its primary key as text on `publisher_subject`, written by `Acceptance.subject_of()`, the same identifier an acceptance uses. An unsaved account is refused with `RecordError` before anything changes. The version holds nothing else about the person. `publisher_display` is `None` for a draft, the account's string for an existing account, "Account removed" when the account is gone and the subject stays, and "Unknown publisher" when nobody was recorded.

### The kind

`Document.kind` is `Document.Kind.AGREED` ("Agreed to") by default or `Document.Kind.NOTICE` ("Notice"). It belongs to the document, never a version, is not frozen by publication, and is not indexed. Changing it writes, edits and removes no version and no acceptance. A notice's versions are numbered, published, superseded, frozen and served exactly like any other. Its page never carries the "Agreed on" line (`VersionLeadMixin.get_page_lead()`), and the document list beside every page includes notices. A notice is never outstanding and an acceptance of one is refused (FS-007).

### The slug

A slug is lowercase letters and digits joined by single hyphens (`lowercase_slug`), unique, up to 100 characters, and not one of `Document.RESERVED_SLUGS`, which `unreserved_slug` refuses with the code `reserved`. Both validators run in forms and `full_clean()`, not on a plain ORM write, and the fixed routes are listed ahead of `<slug:slug>/` so a reserved address always answers with the package's page. A declared document's slug is fixed while its stored slug is in `MVP_COMPLIANCE_DOCUMENTS`, refused with `DeclaredDocumentError` and `Document.DECLARED_SLUG_MESSAGE`. Any other slug is fixed once a version is current or superseded, refused with `PublishedVersionError` and `Document.SLUG_FIXED_MESSAGE`. When both hold, the declared refusal is raised. `Document.save()` checks only when the slug is written and differs from the stored one; `DocumentQuerySet.update()` and `bulk_update()` refuse any slug value on such a row. `bulk_create(update_conflicts=True)`, `Document._base_manager` and a historical model in a migration are not guarded. The name, kind and enforcement stay editable, and the pages keep their address.

### Declared documents

`MVP_COMPLIANCE_DOCUMENTS` maps each declared slug to a name and is empty when unset; `declared_documents()` reads it each time. `create_declared_documents`, connected to `post_migrate` for the package's app, runs after every `migrate`, test database creation and `flush`. It reads the historical `Document`, returns when the model is absent or the router does not migrate it to that database, and works through `using`. It finds the declarations no document's slug answers to, checks every one with `declaration_faults()` (the slug and name fields' own `clean()`, a name with surrounding spaces, a name another document holds, two declarations giving one name), and raises `ImproperlyConfigured` listing every fault, in English, before writing anything. Otherwise it creates each missing document with its slug and name in one transaction, and the model's defaults give the kind and enforcement. It never updates or deletes a document, so a declared document deleted before it has a version is created again on the next migrate. A slug changed in the setting is a new declaration. A test or seed that creates a document with a declared slug or name fails, and fetches the declared one instead.

### Exceptions

Every refusal raises one of the package's own exceptions from `mvp_compliance.exceptions`, none of which subclasses `ValidationError`, so form and admin code cannot swallow it into a field error (ADR 0003): `PublishError` for a publication refused, `PublishedVersionError` for a change to or deletion of a published version or a published document's slug, and `DeclaredDocumentError` for a change to a declared slug. Every message is translatable.

## Decisions

Full reasoning, rejected alternatives and history: [decisions.md](decisions.md). Research: [research.md](research.md).

- **Wording lives in versions, never on the document**, and the package ships no list of document kinds beyond agreed and notice.
- **Publication takes effect immediately** (ADR 0001) and is one-way: no rollback, no scheduling, no retirement.
- **A version is numbered when it is published, by year** (ADR 0018); the package assigns it, and there is no author-supplied label.
- **One version in force is held by two mechanisms**, a partial unique constraint and a row lock (ADR 0005).
- **Immutability is enforced on `save()` and on the queryset, and the manager is used in migrations** (ADR 0004); deletion of a document holding versions is refused by the foreign key (ADR 0002); the HTML is rendered and stored once, at publication.
- **Refusals raise package exceptions, never `ValidationError`** (ADR 0003).
- **`VersionManager` forwards queryset methods explicitly** (ADR 0006).
- **The publisher is kept as the account and its identifier**, so a removed account leaves a trace and no name.
- **The kind belongs to the document, defaults to agreed, and can always be changed**; changing it never touches a recorded acceptance.
- **A document's address is fixed once a version is published** (ADR 0019), or from the start when the project declares it.
- **A project declares the documents it links to in a setting, and migrating creates the missing ones** (ADR 0026); a faulty declaration stops the run, and kind and enforcement are never declared.

## Out of scope

- Writing, previewing and publishing in the admin, the summary of changes, the documents list, choosing the kind and enforcement there, the slug suggested and shown read-only, the publisher shown, and refusing a next version identical to the one in force: FS-002.
- Locking a version for translation, returning it to draft, and translations: FS-003.
- The document's page, `?version=`, the version switcher and the dates a version was in force: FS-004.
- Comparing two versions: FS-005.
- The `version_published` signal and the two emails: FS-006.
- What a person still owes, the refusal of an acceptance of a notice, and what changing the kind does to what is outstanding: FS-007.
- Enforcement, the skip-agreement permission and `since_last_accepted_by()` as the agree page uses it: FS-008.
- Retiring a document, scheduled publication, and a label of an author's own on a version: not part of the package.
- A template tag that hides a link until its document has a version in force: not part of the package.

## Code

- `mvp_compliance/models.py` (`Document`, `Document.Kind`, `Document.RESERVED_SLUGS`, `Document.SLUG_FIXED_MESSAGE`, `Document.DECLARED_SLUG_MESSAGE`, `Document.save`, `Document.current`, `DocumentQuerySet.update`, `DocumentQuerySet.in_force`, `DocumentManager`; `Version`, `Version.Status`, `Version.UNPUBLISHED`, `Version.publish`, `Version.save`, `Version.delete`, `Version.stored_row`, `Version.refuse_if_changed_since_read`, `Version.refuse_if_published_wording_changed`, `Version.is_published`, `Version.publisher_display`, `Version.frozen_fields`, `Version.frozen_field_keys`, the constraints `unique_version_number_per_document`, `one_current_version_per_document`, `version_status_agrees_with_its_publication`; `VersionQuerySet.update`, `delete`, `published`, `drafts`, `current`, `with_replaced_at`; `VersionManager`; `PUBLISHED_FROZEN_FIELDS`, `PENDING_FROZEN_FIELDS`, `same_wording`, `lowercase_slug`, `unreserved_slug`, `declared_documents`, `Acceptance.subject_of`)
- `mvp_compliance/rendering.py` (`MarkdownRenderer`, `get_renderer`; setting `MVP_COMPLIANCE_RENDERER`)
- `mvp_compliance/management.py` (`create_declared_documents`, `declaration_faults`; setting `MVP_COMPLIANCE_DOCUMENTS`), `mvp_compliance/apps.py` (`MvpComplianceConfig.ready`, which connects it to `post_migrate`)
- `mvp_compliance/exceptions.py` (`PublishError`, `PublishedVersionError`, `DeclaredDocumentError`)
- `mvp_compliance/views.py` (`VersionLeadMixin.get_page_lead`), `mvp_compliance/urls.py` (the fixed routes ahead of `document`)
- `mvp_compliance/migrations/0001_initial.py`
- Docs: `docs/models.md` (`Document`, `Version`), `README.md`, `CONTEXT.md` (**Document**, **Notice**, **Declared document**, **Slug**, **Version**, **Published**, **Publisher**, **Draft**, **Current**, **Superseded**), `CONSTITUTION.md` Articles XI and XII, and `docs/adr/0001-publication-takes-effect-immediately.md`, `0002-document-deletion-is-refused-by-the-foreign-key.md`, `0003-refusals-raise-package-exceptions.md`, `0004-migrations-are-the-one-route-immutability-cannot-close.md`, `0005-one-version-in-force-is-held-by-two-mechanisms.md`, `0006-version-manager-forwards-queryset-methods-explicitly.md`, `0018-a-version-is-numbered-when-it-is-published.md`, `0019-a-documents-address-is-fixed-once-a-version-is-published.md`, `0026-a-project-declares-the-documents-it-links-to-in-a-setting.md`
