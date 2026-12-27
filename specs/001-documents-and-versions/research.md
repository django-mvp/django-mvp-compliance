# FS-001 research

Built from:

- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/001-legal-documents-kept/research.md (all of it: the opening and R1 to R6)
- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/007-read-only-documents/research.md (the opening, "A version read through its document's related manager already knows its document" and "The migration"; the two sections on the routes that answer "still has to accept" and create an acceptance are in FS-007, "The admin form" in FS-002)
- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/011-declared-documents/research.md (all of it: the opening and every section)
- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/005-announcing-a-version-published/research.md (the opening and R3, removing an account that published a version)
- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/008-agreed-documents-in-account-area/research.md ("The address, and a slug that could take it", which FS-009 also carries for the list's address)

Each section below keeps its own numbers. A D-number, and an FR-, SC- or US-number, belongs to the old specification named in its section's "From" line; a T-number names a task in that specification's task list, and a code such as ARCH-001, SEC-001, SPEC-001 or DR-002 names a finding of the design review recorded in that specification. The old specifications are named by their numbers: 001 (legal documents kept as versioned records), 007 (documents that are read but never agreed to) and 011 (declaring the documents a site links to), all three now FS-001, and the shares taken from 005 (announcing that a version was published: the publisher kept on the version), 006 (documents readable as pages: the slug) and 008 (what a person agreed to, in the account area: the reserved slugs), whose other material is in FS-006, FS-004 and FS-009. Where the text names an old specification in its "FS-0NN" form and means a subject the package has now, it carries the new number of the specification that holds that subject; where it means the old specification itself, the prefix is dropped. In 001's research, R1 to R6 name its own sections; every other R-number ("R2", "R5", "R10") is an item of `docs/ROADMAP.md`. An "Article" is an article of `CONSTITUTION.md`. A file the text names beside it (`spec.md`, `plan.md`, `tasks.md`, `sketch.md`) belonged to the old specification's own folder. Issue and pull request numbers are this repository's: #4, #65 and #112 are the issues 001, 007 and 011 were written for, and #5 is the issue for the screens where a version is written and published (FS-002). File and line references point at the code as it stood when each section was written.

## How this research was done

From 001.

What had to be settled before the plan could be written. Each item names the question, what was
found, and what the plan does about it.

From 005.

The questions the design rests on, each answered from the code on main or from Django's own source
as the project resolves it (Django 5.2.17 in the development virtualenv), never from recollection.

From 007.

The evidence behind the choices in its `plan.md`. Citations are to the Django the project
resolves (6.1.1 in `.venv`) and to this repository on `origin/main` at `4e7973f`.

From 011.

Written against main at `4e241d2`. There is no `planning-notes.md` and no sketch.

## One version in force

From 001.

### R1 — How "at most one version in force" survives two publishes at once

**Question**: FR-007 requires exactly one current version per document even when two publishes race.
Application-level code that reads the current version, supersedes it and then promotes a new one is
a read-modify-write, and two of them interleave.

**Found**: Django supports partial unique indexes through `UniqueConstraint(condition=...)` on
SQLite and PostgreSQL, and **not** on MySQL or MariaDB. `supports_partial_indexes` defaults to
`True` (`django/db/backends/base/features.py:303`) and MySQL's backend sets it to `False`
(`django/db/backends/mysql/features.py:45`, comment: "Neither MySQL nor MariaDB support partial
indexes"). On a backend without support, Django does not raise: it emits system check `models.W036`
and omits the constraint (`django/db/models/constraints.py:392-405`). A constraint that is silently
absent is worse than one that fails loudly, so this is stated rather than assumed.

The row lock is the other half. `select_for_update()` takes real row locks on PostgreSQL and MySQL.
SQLite ignores it, and does not need it: it serialises writers at the database level.

So the two mechanisms cover the three backends between them, and neither covers all three alone:

| Backend | Partial unique index | `select_for_update()` |
|---|---|---|
| SQLite | enforced | ignored — writers already serialise |
| PostgreSQL | enforced | real row lock |
| MySQL / MariaDB | **silently omitted** | real row lock |

**Plan**: `publish()` takes the row lock inside a transaction *and* the partial unique constraint is
declared. On SQLite and PostgreSQL the constraint is the backstop and the lock is ergonomics; on
MySQL the lock is the whole of it. Tested on SQLite, which is what this repository's CI runs
(`tests/settings.py` uses an in-memory SQLite database and no workflow starts a database service) —
a direct attempt to write a second current row must raise `IntegrityError`, and two publishes must
leave exactly one current version. See D11 for what a MySQL-backed host project is and is not
promised.

## Immutability and deletion

From 001.

### R2 — Where immutability can actually be enforced

**Question**: FR-011 says the rule lives with the data rather than with any one caller, and names
shell sessions, management commands and shipped data migrations as routes that must fail.

**Found**: Django offers no declarative "this row is now read-only". A `CheckConstraint` compares
columns within a row and cannot see the previous value, so it cannot express "unchanged". Database
triggers can, but they are per-backend SQL and this package supports three backends through the
host project's choice, so shipping trigger DDL in a migration means maintaining three dialects and
a fourth path for any backend a host project brings.

What Django does offer covers every route this package can reach:

- `Model.save()` is the single funnel for instance writes, including from a shell and from a
  management command.
- `QuerySet.update()` and `QuerySet.delete()` are the bulk routes, and both can be overridden on a
  custom `QuerySet` and reached through a `Manager`.
- `Manager.use_in_migrations = True` makes the historical model inside a migration use this
  package's manager, so a shipped data migration calling `.update()` hits the same refusal.

The residue is a shipped data migration that calls `save()` on a historical instance: historical
models are rebuilt from migration state and do not carry custom `save()`. That is a route this
package writes rather than one it offers to anybody else, so it is closed by not writing one, and a
test asserts no shipped migration writes to a published version.

`bulk_update()` needs no guard of its own: it builds `Case`/`When` expressions and then calls
`self.filter(pk__in=pks).update(**update_kwargs)` on a queryset of the same class
(`django/db/models/query.py:920-923`), so an override on `update()` already intercepts it. One
detail follows from the same lines — `update_kwargs` is keyed on `field.attname`, so a guard that
compares against field *names* alone misses `document_id`. The guard compares against both.

**Plan**: enforcement on `save()` and on the queryset's `update()` and `delete()`, with
`use_in_migrations = True` on the manager. `bulk_update()` is covered transitively and is tested
anyway, because "covered transitively" is a claim about Django's internals and a test is what keeps
it true. One test per route, per SC-003, and the residue named in `decisions.md` rather than left
unstated.

### R3 — Deleting a document without opening a hole under the versions

**Question**: FR-014 forbids deleting a published version and forbids deleting a document that holds
one. `decisions.md` D6 also says a document created by mistake and never published can still be
deleted.

**Found**: `on_delete=CASCADE` would take published versions with the document, and `QuerySet.delete()`
never calls `Model.delete()`, so an override on the model alone leaves the bulk route open.
`on_delete=PROTECT` is enforced by Django's deletion collector on every route — instance delete,
queryset delete, cascade from a third model, and the historical model inside a migration, since
`on_delete` is part of the field rather than of the model class.

**Plan**: `PROTECT` on the version's document foreign key. A document holding any version cannot be
deleted; discarding its drafts first (FR-005) returns it to the freshly-created state and it deletes
normally. This is stricter than D6 by one step and is recorded as D8 rather than assumed.

## Rendering at publication

From 001.

### R4 — Markdown and the allow list

**Question**: Article XII requires rendering through a sanitiser with an explicit allow list, and
the package declares no Markdown library yet.

**Found**:

- **Python-Markdown** (`markdown`) is the long-standing default in Django projects, ships the
  `extra` extension set, and is actively maintained.
- **`bleach`** was the usual sanitiser and was deprecated by its maintainers in 2023. Its own
  documentation points users at **`nh3`**, Python bindings for the Rust `ammonia` library, which is
  maintained, fast, and takes an explicit tag and attribute allow list.

**Plan**: `markdown` for rendering and `nh3` for sanitising, both declared as runtime dependencies
with the justification Article VII requires. The allow list is explicit class configuration on a
single renderer class, not a module-level constant, so a host project overrides it by subclassing —
which is what Article X says a class is for.

### R5 — How a "markup rendering configuration change" is expressed

**Question**: US-4 scenario 3 requires the stored output to survive a change to the markup rendering
configuration, so such a configuration has to exist and be changeable for the scenario to be
testable at all.

**Found**: Django's own idiom for a swappable implementation is one setting naming a dotted path,
resolved through `django.utils.module_loading.import_string`. That is one setting rather than one
per knob, and it is the same shape a host project already knows from `DEFAULT_FILE_STORAGE`,
`AUTH_PASSWORD_VALIDATORS` and their neighbours.

**Plan**: one setting, `MVP_COMPLIANCE_RENDERER`, naming the renderer class. The extension list and
the allow list are class attributes on it, so overriding either means subclassing and pointing the
setting at the subclass. The test for US-4 scenario 3 swaps the renderer with `override_settings`
and asserts the stored HTML is unchanged.

## Prior art

From 001.

### R6 — Prior art, and what it does differently

From `docs/brainstorm.md`, re-checked against the two packages' current source:

- **`django-termsandconditions`** is already multi-document and already database-backed, so neither
  of those is the gap. Its published rows stay mutable: editing `TermsAndConditions.text` silently
  rewrites what a user is recorded as having accepted. It also carries an author-supplied
  `version_number` while computing the active version from a separate date field, so the number
  orders nothing — the two-sources-of-truth defect D2 exists to avoid.
- **`django-tos`** is genuinely single-document.

Neither stores the rendered output, so both re-render at request time, which is what Article XII
prohibits.

**Plan**: nothing is borrowed. The observations are already carried by `decisions.md` D2 and by
Articles XII and XIII; this entry records that the source was checked rather than remembered.

## The publisher

From 005.

### R3 — Can removing an account clear a field that `VersionQuerySet.update()` refuses?

**Question.** The publisher is frozen (FR-009), and removing the account must still succeed and
clear the foreign key (FR-013). `VersionQuerySet.update()` refuses any update touching a frozen
field on a published row.

**Finding.** Yes, because the collector never uses that queryset. `Collector.related_objects()`
builds its queryset from `related_model._base_manager` (`django/db/models/deletion.py:406`), and the
field update runs as `combined_updates.update(...)` on that queryset (`deletion.py:484-485`).
`Version.Meta` sets no `base_manager_name`, so `_base_manager` is a plain `Manager` whose queryset
has no guard. `SET_NULL` carries `lazy_sub_objs = True` (`deletion.py:71-73`), so the update does go
through a queryset rather than `UpdateQuery.update_batch`, but it is the plain one.

The relation is found even with `related_name="+"`: `get_candidate_relations_to_delete()` reads
`opts.get_fields(include_hidden=True)` (`deletion.py:89`).

**Consequence.** Plain `SET_NULL` is correct. The one change that would break account removal is
setting `Meta.base_manager_name` to `VersionManager`. The field's comment says so and T004 is the
test that would fail.

## The kind

From 007.

### A version read through its document's related manager already knows its document

`django/db/models/fields/related_descriptors.py:784`: the reverse manager sets
`queryset._known_related_objects = {self.field: {rel_obj_id: self.instance}}`, so every version it
returns has `document` set to the instance the manager came from, without a query.
`DocumentView.get_version()` reads `self.object.versions.published().with_replaced_at()`
(`views.py:79`), so `version.document.kind` in the subtitle mixin costs nothing.

### The migration

`AddField` with a non-callable `default` writes that default into every existing row as part of the
schema change. No data migration is needed, and none is allowed (`tests/test_migrations.py`,
`TestMigrationOperations`, ADR 0004). The existing `TestPublisherMigration` shows the pattern for a
test that builds rows at an earlier migration state and reads them back after migrating forward.

## Reserved slugs

From 008.

### The address, and a slug that could take it

The package's URLconf has one route, `<slug:slug>/` (`mvp_compliance/urls.py`). A fixed route listed
ahead of it wins, so `agreed/` placed first never answers with a document. That settles the second
half of FR-014 by itself.

The first half, refusing the slug, has an existing seam: `Document.slug` carries the field validator
`lowercase_slug` (`models.py:37`, `models.py:145`), which the admin's form runs. A second validator
on the same field refuses a reserved slug in the same place and with the same mechanics. A field's
validators are part of its deconstruction, so this needs a schema-only migration that changes no
column.

A document already published under the slug `agreed` before the upgrade would stop being reachable,
and its slug is frozen (`Document.save()`, `models.py:175`). No route in the package can repair
that, so the CHANGELOG has to say it.

## Declared documents

From 011.

### Prior art

How other Django code handles code that refers to a row which may not exist yet, read from each
project's source:

| Package | Where the declaration lives | A missing row when referenced | When rows are created |
|---|---|---|---|
| Django permissions | `Meta.permissions` | not applicable | `post_migrate`, missing rows only, never updated or deleted (`django/contrib/auth/management/__init__.py`, `create_permissions`) |
| Django sites | the framework | not applicable | `post_migrate`, only when the table is empty (`django/contrib/sites/management.py`, `create_default_site`) |
| django-dynamic-preferences | a class in an autodiscovered registry | created with the default | on read, or the `checkpreferences` command |
| django-constance | settings | the default, written on read | on read |
| Wagtail settings | a model class | created | on read |
| django-legaltext | a field naming the slug | created with an empty version | on read |
| django CMS `page_url` | a template id | empty, or raises when `DEBUG` is on | never |

The feature follows the first two rows: created after migrating, missing rows only. Creating on
read is rejected in `decisions.md` D2.

### How a declared document is created

A `post_migrate` receiver connected in `MvpComplianceConfig.ready()` with `sender=self`, so it runs
once per `migrate`, after every migration, on test database creation and after each `flush`. It
follows `create_default_site`:

- the `using` and `apps` arguments it is given, the historical `Document` from
  `apps.get_model("mvp_compliance", "Document")`, returning when the model is absent (a `migrate`
  back to zero) and when `router.allow_migrate_model(using, Document)` says no;
- the module is `mvp_compliance/management.py`, as `django.contrib.sites` names its own.

The historical model has the field defaults, so `kind` and `enforced` start as they do for a
document made in the admin (FR-003) without the receiver naming either.

### Checking a declaration before anything is written

Every missing declaration is checked first and nothing is written unless all pass (FR-008):

- slug and name: `Document._meta.get_field("slug").clean(value, None)` and the same for `name`,
  which run `lowercase_slug`, `unreserved_slug`, the length limits and the blank check the admin
  already runs;
- a name that belongs to another document under a different slug, read from the database, named
  in the message by that document's slug;
- two declarations that give the same name.

A failure raises `ImproperlyConfigured` with every fault listed, each naming its declaration. It is
Django's exception for a settings value that cannot work, and `migrate` stops with its message.
The creation runs in one `transaction.atomic(using=using)`.

### The slug lock

`Document.save()` and `DocumentQuerySet.update()` already refuse a slug change once a version is
published (ADR 0019). The same two places refuse it while the stored slug is declared, and the
admin's `get_readonly_fields()` adds `slug` for a declared document the way it does for a published
one. `get_prepopulated_fields()` already drops the prepopulation whenever the slug is read-only.

The refusal raises a new package exception, `DeclaredDocumentError`. ADR 0003 has every refusal
raise a package exception, and `PublishedVersionError` names a different breach.

Which slugs are declared is read from the setting at the point of use, never cached, as
`acceptances_survive_account_removal()` already does, so tests can override it.

### What already exists

```
the setting's reader               · 7, new     · searched models.py, checks.py; acceptances_survive_account_removal() is the pattern
creating rows after migrate        · 4, Django  · django.db.models.signals.post_migrate, as django.contrib.sites
slug and name validation           · 2, repo    · Document fields' clean(): lowercase_slug, unreserved_slug, max_length
the refusal to migrate             · 4, Django  · django.core.exceptions.ImproperlyConfigured
the slug lock in save() and update · 2, repo    · Document.save(), DocumentQuerySet.update() (ADR 0019)
the read-only slug in the admin    · 2, repo    · DocumentAdmin.get_readonly_fields(), get_prepopulated_fields()
the refusal's exception            · 7, new     · exceptions.py holds four, none for this breach
a template tag                     · 1, not needed · decisions.md D3
```

### The demo

`demo/settings.py` declares the three documents `demo/templates/demo/landing.html` links to.
`seed_demo` finds documents with `get_or_create(name=...)`, which finds a declared one, but its
`defaults` then never set the impressum's kind. The command sets the kind of a document it is about
to seed when it differs.

### The test settings

`tests/settings.py` declares nothing, so no test database gains a document it did not create.
Tests that need declarations override the setting and call the receiver, or run `migrate`.
