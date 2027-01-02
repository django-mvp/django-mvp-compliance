# FS-007: The record of who agreed to which version

**Serves**: G2 (What a person agreed to can be produced later, exactly as they saw it), G3 (A user who has not accepted the current version is asked to before they continue), G6 (The documents a site actually needs are handled the same way: privacy policy, terms, user agreements, cookie policy)

A developer records that a person agreed to a document by writing an `Acceptance`: the account, the exact published version, the moment, and the account's primary key as text, which outlives the account. `Acceptance.objects.record()` writes one and `record_many()` writes several in one batch, all or nothing. An acceptance points at a version, never at a document, and once written nothing in the package changes or deletes it. Agreeing to a later version is a second record; agreeing to the same version again leaves the one record there is. From the records the package answers what a person still owes: `Document.objects.outstanding_for(user)` names every document people agree to whose version in force that person has not accepted, in one query however many documents there are, and `document.is_outstanding_for(user)` asks the same of one. A notice is never outstanding, and recording an acceptance of one is refused. Changing a document's kind moves what is outstanding and never touches a recorded acceptance. By default acceptances outlive the account they name, and `MVP_COMPLIANCE_ACCEPTANCES_SURVIVE_ACCOUNT_REMOVAL` lets a project remove them with it. The address a request came from is held only when the project turns `MVP_COMPLIANCE_RECORD_IP_ADDRESS` on. This spec adds no page: the page that asks a person to agree is FS-008.

## User stories

### US-1 — A developer records a person's acceptance of a published version — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a saved account and a published version, **When** `Acceptance.objects.record(user, version)` is called, **Then** one acceptance exists naming that account, that version and the moment it was recorded, with the account's primary key as text in `subject`.
2. **Given** a version that has never been published, a draft or a pending one, **When** its acceptance is recorded, **Then** it is refused with `RecordError` and nothing is written.
3. **Given** a superseded version, **When** a person's acceptance of it is recorded, **Then** it is recorded, because the person may have read it before the next version was published, and the document is still outstanding for them.
4. **Given** a document rather than one of its versions, **When** a developer looks for a way to record an acceptance of it, **Then** there is none: `Acceptance` has no document field, no manager method takes a document, and passing one to `record()` fails.
5. **Given** an acceptance of a version that is later superseded, **When** the acceptance is read afterwards, **Then** it still points at the version the person accepted.
6. **Given** an account that has not been saved, **When** its acceptance is recorded, **Then** it is refused with `RecordError` before anything is written.
7. **Given** `RecordError` or `RecordedAcceptanceError`, **When** a caller catches `ValidationError`, **Then** neither is caught, because neither subclasses it.

### US-2 — A developer cannot change or delete a recorded acceptance — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** an acceptance, **When** any of its fields is changed and it is saved, **Then** `RecordedAcceptanceError` is raised and the stored row is unchanged.
2. **Given** an acceptance, **When** it is changed through `update()` or `bulk_update()`, **Then** `RecordedAcceptanceError` is raised and the row is unchanged, and an `update()` that matches no row is refused too.
3. **Given** an acceptance, **When** it is deleted, one instance or through a queryset, **Then** `RecordedAcceptanceError` is raised and the acceptance stays.
4. **Given** a migration, **When** it reads the historical `Acceptance` model, **Then** that model's manager is `AcceptanceManager`, with the same refusals of `update()` and `delete()`, and no migration the package ships runs Python or SQL of its own.

### US-3 — A developer records a later version as a second record, and a repeat as the same one — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a person who accepted one version of a document, **When** they accept the next and then a third, **Then** they hold three acceptances and the first two are exactly as they were written.
2. **Given** a person with acceptances of several versions, **When** `Acceptance.objects.for_person(user)` is read, **Then** every one of them comes back, in the order they happened.
3. **Given** a person who has accepted a version, **When** their acceptance of that same version is recorded again, **Then** it succeeds, returns the record that already exists, and they still hold exactly one acceptance of it.
4. **Given** two people, **When** each accepts the same version, **Then** each has their own acceptance and neither is mistaken for the other.
5. **Given** two attempts to record the same person's acceptance of the same version at the same moment, **When** both complete, **Then** exactly one acceptance exists, and the database refuses a second row for the same person and version.

### US-4 — A developer records several acceptances at once — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a person and several published versions, **When** `Acceptance.objects.record_many(user, versions)` is called, **Then** one acceptance per version exists for that person, each with the same subject and the same moment.
2. **Given** a batch holding a version the person already accepted, **When** it is recorded, **Then** that version is passed over and its acceptance is left exactly as it was, and the others are written.
3. **Given** a batch holding a version that has never been published, **When** it is recorded, **Then** `RecordError` is raised and nothing in the batch is written, the other versions included.
4. **Given** a batch holding a version of a notice, **When** it is recorded, **Then** `RecordError` is raised and nothing in the batch is written, the other versions included.
5. **Given** an account that has not been saved, **When** a batch is recorded for it, **Then** `RecordError` is raised and nothing is written.
6. **Given** an empty batch, **When** it is recorded, **Then** nothing is written and nothing is raised.
7. **Given** `MVP_COMPLIANCE_RECORD_IP_ADDRESS` on and a request, **When** a batch is recorded, **Then** each acceptance holds the request's `REMOTE_ADDR`, and with the setting off none does.
8. **Given** a batch of one version and a batch of five, **When** each is recorded, **Then** both cost the same number of queries.
9. **Given** a project receiver connected to `pre_save` or `post_save` for `Acceptance`, **When** a batch is recorded, **Then** the receiver is not called, where `record()` would have called it.

### US-5 — A developer asks what a person still owes — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a person who accepted the version in force of a document, **When** that document is asked about for them, **Then** it is not outstanding: `document.is_outstanding_for(user)` is `False` and `Document.objects.outstanding_for(user)` leaves it out.
2. **Given** a person who never accepted anything for a document with a version in force, **When** it is asked about, **Then** it is outstanding for them.
3. **Given** a person who accepted a version that has since been superseded, **When** the document is asked about, **Then** it is outstanding, because what is in force is not what they accepted.
4. **Given** a person and several documents, **When** `outstanding_for(user)` is read, **Then** it names exactly the documents whose version in force they have not accepted.
5. **Given** a document with no published version, **When** it is asked about for anyone, **Then** it is not outstanding, because nothing is in force to accept.
6. **Given** a person with nothing outstanding anywhere, **When** `outstanding_for(user)` is read, **Then** it is empty, a normal answer and not an error.
7. **Given** a document created without anyone choosing its kind, **When** a version of it is in force, **Then** it is outstanding for every person who has not accepted that version.
8. **Given** a document that is not enforced, **When** what a person has outstanding is asked, **Then** it is still outstanding for everyone who has not accepted its version in force, because these answers ignore enforcement.
9. **Given** one document, or fifty documents with notices among them, **When** `outstanding_for(user)` is read, **Then** it costs the same number of queries.

### US-6 — A developer can rely on a notice never being outstanding and never accepted — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a notice with a version in force, **When** it is asked about for any person, **Then** `is_outstanding_for` is `False` and `outstanding_for` leaves it out, while the documents people agree to are answered as before.
2. **Given** a notice with only drafts, **When** it is asked about, **Then** it is outstanding for nobody.
3. **Given** a version of a notice, the version in force or a superseded one, **When** a person's acceptance of it is recorded, **Then** it is refused with `RecordError` and no acceptance is created, every time it is asked.
4. **Given** a version of a notice, **When** an acceptance of it is created with `Acceptance.objects.create()` or by saving a new `Acceptance(...)`, **Then** it is refused with `RecordError`.
5. **Given** a batch passed to `Acceptance.objects.bulk_create()` holding one version of a notice, **When** it is written, **Then** `RecordError` is raised and none of the batch is written, and a batch of versions of documents people agree to is written as usual.
6. **Given** a document instance loaded before the document was made a notice, **When** an acceptance of its version is recorded, **Then** it is refused, because the kind is read from the database.
7. **Given** a version of a notice, **When** an acceptance of it is written with `acreate()`, `aget_or_create()` or `abulk_create()`, **Then** it is refused the same way.

### US-7 — A developer changes a document's kind without touching what was recorded — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a document people agree to with recorded acceptances, **When** it is made a notice, **Then** every one of those acceptances still exists, unchanged, and still appears in everything held about the person it names.
2. **Given** a document people agree to that has just been made a notice, **When** what a person who never accepted it still owes is asked, **Then** it is not among it.
3. **Given** a person who accepted a document's version before the document was made a notice, **When** their acceptance of that version is recorded again, **Then** it is refused with `RecordError` and their earlier acceptance stays as it was.
4. **Given** a notice made into a document people agree to, **When** what a person still owes is asked, **Then** it is outstanding unless that person has accepted its version in force.
5. **Given** a person who accepted a document's version in force before it was made a notice, **When** it is made a document people agree to again, **Then** that acceptance counts again and nothing is outstanding for them.

### US-8 — A developer decides whether acceptances outlive the account they name — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a person with acceptances and `MVP_COMPLIANCE_ACCEPTANCES_SURVIVE_ACCOUNT_REMOVAL` unset, **When** their account is removed, **Then** the removal succeeds and each acceptance stays, its `user` cleared, still holding the subject and the version accepted.
2. **Given** acceptances whose account is gone, **When** `Acceptance.objects.for_subject(subject)` is read with the stored identifier, **Then** they come back together, in the order they happened.
3. **Given** a person with acceptances and the setting `False`, **When** their account is removed, **Then** none of their acceptances remain.
4. **Given** either setting, **When** one account is removed, **Then** every other person's acceptances are untouched.
5. **Given** an account removed and a new one created with the same username, **When** the new account's acceptances are read, **Then** there are none: it inherits nothing.
6. **Given** the model, **When** the account-removal path is inspected, **Then** `keep_or_remove_acceptances` carries no `lazy_sub_objs` attribute and `Acceptance.Meta` sets no `base_manager_name`, so removing an account never runs through the queryset that refuses changes.

### US-9 — A developer chooses to keep the address an acceptance came from — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** the package's defaults, **When** an acceptance is recorded, with or without a request, **Then** it holds the account, the subject, the version and the moment, and no address.
2. **Given** `MVP_COMPLIANCE_RECORD_IP_ADDRESS = True`, **When** an acceptance is recorded with a request, **Then** it holds the request's `REMOTE_ADDR`.
3. **Given** the setting on and a request whose forwarded headers name a different address, **When** an acceptance is recorded, **Then** it holds `REMOTE_ADDR` and no header is read.
4. **Given** the setting on, **When** an acceptance is recorded with no request, **Then** it holds no address and nothing is raised.
5. **Given** acceptances recorded before the setting was turned on, and others while it was on, **When** the setting is turned on and then off again, **Then** each still holds exactly what it held when it was written.

## Behaviour

### The record

An acceptance holds `user`, a nullable foreign key to the project's user model; `subject`, that account's primary key as text, written once by `Acceptance.subject_of()`; `version`, a foreign key to a published `Version` with `on_delete=PROTECT`; `accepted_at`, set by the recording method rather than by `auto_now_add`; and the optional `ip_address`. `subject` and `accepted_at` are not editable. A null `user` means one thing only: the account has since been removed, never that the acceptor was unknown. The constraint `one_acceptance_per_person_per_version` is over `subject` and `version`, not `user`, so it still holds once `user` is cleared. Acceptances are ordered by `accepted_at`, then primary key. An acceptance belongs to a signed-in account; there is no acceptance by a visitor and no way to withdraw one.

### Recording

`Acceptance.objects.record(user, version, request=None)` refuses a version whose `is_published` is false, then refuses a notice's version with `Acceptance.refuse_if_notice()` before `get_or_create()`, so a person who accepted a document before it became a notice is refused rather than handed back their old record. It then derives the subject, which refuses an unsaved account, and calls `get_or_create()` on the subject and version. A repeat returns the existing record untouched, including when two attempts race, because `get_or_create()` re-reads after an `IntegrityError` inside its own savepoint. Any published version is accepted, the one in force or a superseded one; what is outstanding is still measured against the version in force. The refusal of a draft lives in `record()` and `record_many()` only; `Acceptance.objects.create()`, saving a new instance and `bulk_create()` do not check it, and issue https://github.com/django-mvp/django-mvp-compliance/issues/202 covers that, and a `subject` that disagrees with `user`.

### Never changed or deleted

`Acceptance.save()` refuses a row that already exists in the database. `AcceptanceQuerySet.update()` refuses every call, whatever it matches, and `bulk_update()` goes through it. `AcceptanceQuerySet.delete()` and `Acceptance.delete()` refuse every delete. Each raises `RecordedAcceptanceError`. `AcceptanceManager.use_in_migrations` gives a historical model in a migration the same queryset, and the package ships no migration that runs Python or SQL (ADR 0004). The one route that removes acceptances is the account removal the project configured (below), which the deletion collector performs through Django's own query machinery and not through the refusing queryset.

### Recording several at once

`Acceptance.objects.record_many(user, versions, request=None)` refuses the whole batch with `RecordError` when any version is unpublished, derives the subject and the address once, stamps every row with the same moment, and hands the rows to `AcceptanceQuerySet.bulk_create()` with `ignore_conflicts=True`. That refuses a batch naming a notice's version in one query and inserts the rest in one write, inside the transaction `bulk_create()` opens, so the batch is written whole or not at all. A version already accepted is passed over by the unique constraint, leaving its record as it was. It returns nothing; the records are read back with `for_person()`. It sends no `pre_save` or `post_save` signal, and it needs a database that can ignore conflicts on insert: SQLite, PostgreSQL, MySQL and MariaDB can, Oracle raises `NotSupportedError` (ADR 0022). On MySQL and MariaDB the write becomes `INSERT IGNORE`; issue https://github.com/django-mvp/django-mvp-compliance/issues/204 reports that this can drop a row without raising. `record()` keeps its own path because it returns the acceptance and sends the save signals.

### Notices

A version of a notice is refused by `record()`, `record_many()`, `create()` and saving a new `Acceptance`, and by `AcceptanceQuerySet.bulk_create()`, which refuses the whole batch, and so by their async forms. `refuse_if_notice()` asks the database in one query for the whole batch, so a document instance read before its kind changed lets nothing through. A historical model in a migration is not refused, because its schema may predate the kind (ADR 0004). `Acceptance._base_manager.bulk_create()` is a plain manager and is not refused; nothing in the package calls it. A notice is never outstanding. Changing a document's kind (FS-001) writes no acceptance: an acceptance recorded before a document became a notice stays, is still produced with everything held about the person, and counts again if the document is made one people agree to.

### What is outstanding

`DocumentQuerySet.outstanding_for(user)`, forwarded by `DocumentManager`, is the documents with a version in force, notices left out, minus those whose version in force has an acceptance with this person's subject: one query with a subquery, so its cost does not grow with the number of documents. `Document.is_outstanding_for(user)` is that queryset narrowed to the document's primary key with `exists()`, never a second expression of the rule. The answer is read from the acceptances each time and never stored. It ignores enforcement; `enforced_outstanding_for()`, which narrows it to enforced documents, is FS-008's. It derives the subject with `subject_of()`, so asking about an account with no primary key, such as an anonymous visitor, raises `RecordError`; issue https://github.com/django-mvp/django-mvp-compliance/issues/204 covers it.

### When the account is removed

`Acceptance.user` has `on_delete=keep_or_remove_acceptances`, a callable that reads `acceptances_survive_account_removal()` when the delete runs and delegates to `SET_NULL` (the default, `MVP_COMPLIANCE_ACCEPTANCES_SURVIVE_ACCOUNT_REMOVAL` unset or `True`) or to `CASCADE` (`False`). The setting is read per delete, not when the class is built. The field stays `null=True`, because Django's check for a missing `null=True` compares `on_delete` with `SET_NULL` by identity and does not see the callable. Giving the callable a `lazy_sub_objs` attribute and setting `Meta.base_manager_name` to `AcceptanceManager` would together route the collector's update into the refusing queryset; neither is present. A surviving record is found by `Acceptance.objects.for_subject(subject)`, and while the account exists by `for_person(user)`, which goes through `subject_of()`. An account recreated with the same username has a new primary key and inherits nothing; issue https://github.com/django-mvp/django-mvp-compliance/issues/203 reports that a primary key that is handed out again breaks this. The package holds nothing that identifies a removed account beyond its primary key, under any setting; a project that keeps acceptances is responsible for its own record of whose identifier that was (ADR 0014), and `docs/models.md` shows a `pre_delete` receiver that writes one. No path erases acceptances because a person asked (ADR 0015); the setting is the one route that removes them, and it carries no record of the removal.

### The optional address

`AcceptanceManager.connecting_address(request)` returns `request.META["REMOTE_ADDR"]` when `MVP_COMPLIANCE_RECORD_IP_ADDRESS` is on and a request is given, and `None` otherwise. It never reads `X-Forwarded-For` or any other forwarded header; a project behind a proxy makes `REMOTE_ADDR` correct (ADR 0010). The address is written only when a row is created, so turning the setting on or off never changes an existing acceptance. The value is stored without checking that it is an address; issue https://github.com/django-mvp/django-mvp-compliance/issues/204 covers that.

### Exceptions

`RecordError` is raised when recording is refused: an unpublished version, a notice's version, an unsaved account. `RecordedAcceptanceError` is raised for any change to or deletion of a recorded acceptance. Neither subclasses `ValidationError` (ADR 0003), and every message is translatable.

## Decisions

Full reasoning, rejected alternatives and history: [decisions.md](decisions.md). Research: [research.md](research.md).

- **An acceptance points at a version, never a document**, and any published version can be accepted; a draft cannot.
- **An acceptance is never edited or deleted by anything the package offers**; the rule is on the model, its queryset and its manager in migrations, and `update()` is refused outright.
- **One record per person and version**, held by a unique constraint; a repeat returns the existing record rather than failing.
- **A submission's acceptances are written in one batch** with `record_many()` beside `record()` (ADR 0022).
- **"Outstanding" covers every document with a version in force and carries no enforcement policy**, is one expression narrowed for one document, and leaves notices out because nobody can accept one (ADR 0009).
- **Recording an acceptance of a notice is refused, not ignored**, and changing the kind never touches a recorded acceptance.
- **An acceptance outlives the account it names unless the project says otherwise**, read by a callable `on_delete`, with the person held twice: the foreign key and the copied primary key (ADR 0008). The project, not the package, links a surviving record to a person (ADR 0014), and acceptances are never erased on request (ADR 0015).
- **The optional address reads `REMOTE_ADDR` and no forwarded header**, off by default (ADR 0010).

## Out of scope

- Documents, versions, publication, the kind itself and the publisher's identifier: FS-001.
- The page that asks a person to agree, which records a submission with `record_many()`; enforcement, `enforced_outstanding_for()` and `since_last_accepted_by()`; the site-wide check: FS-008.
- The account area's list of what a person agreed to and `of_agreed_documents()`: FS-009.
- Producing everything held about a person, `records.produce()` and the admin page behind it: FS-010.
- The acceptances in a person's copy of their data: FS-012.
- Deleting one's own account, and what that page says about acceptances: FS-013.
- Keeping the language and the translation notice a person was shown with their acceptance: issue https://github.com/django-mvp/django-mvp-compliance/issues/156, with no spec yet.
- Cookie choices, which a visitor gives and can change: roadmap item R8, with no spec yet.
- Erasing a person's acceptances on request, withdrawing an acceptance, an acceptance by a visitor who is not signed in, and importing acceptances from a system a site used before: not part of the package.

## Code

- `mvp_compliance/models.py` (`Acceptance` with `user`, `subject`, `version`, `accepted_at`, `ip_address`, the constraint `one_acceptance_per_person_per_version`, `Acceptance.subject_of`, `Acceptance.refuse_if_notice`, `Acceptance.save`, `Acceptance.delete`; `AcceptanceQuerySet.update`, `delete`, `bulk_create`, `for_subject`; `AcceptanceManager` with `use_in_migrations`, `record`, `record_many`, `for_subject`, `for_person`, `connecting_address`; `keep_or_remove_acceptances`, `acceptances_survive_account_removal`; `DocumentQuerySet.outstanding_for`, `DocumentManager.outstanding_for`, `Document.is_outstanding_for`; settings `MVP_COMPLIANCE_ACCEPTANCES_SURVIVE_ACCOUNT_REMOVAL`, `MVP_COMPLIANCE_RECORD_IP_ADDRESS`)
- `mvp_compliance/exceptions.py` (`RecordError`, `RecordedAcceptanceError`)
- `mvp_compliance/migrations/0001_initial.py`
- Docs: `docs/models.md` (`Acceptance`, Immutability, Outstanding, Account removal, Keeping surviving records findable, Recording several at once, Optional evidence), `README.md`, `CONTEXT.md` (**Acceptance**, **Outstanding**, **Notice**), `CONSTITUTION.md` Articles XI and XIV, and `docs/adr/0003-refusals-raise-package-exceptions.md`, `0004-migrations-are-the-one-route-immutability-cannot-close.md`, `0006-version-manager-forwards-queryset-methods-explicitly.md`, `0008-an-acceptance-outlives-the-account-it-names.md`, `0009-outstanding-is-answered-for-every-published-document.md`, `0010-the-package-reads-remote-addr-and-no-forwarded-header.md`, `0014-the-project-links-a-surviving-acceptance-to-a-person.md`, `0015-acceptances-are-never-erased-on-request.md`, `0022-a-submissions-acceptances-are-written-in-one-batch.md`
