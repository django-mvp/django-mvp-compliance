# FS-001 decisions

Built from:

- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/001-legal-documents-kept/decisions.md (all of it: the opening and D1 to D22)
- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/001-legal-documents-kept/spec.md (its Clarifications, session 2026-09-21, every question and answer)
- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/007-read-only-documents/decisions.md (the opening, D1, D2, D5 and D6; D3 is in FS-002, D4 in FS-007)
- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/007-read-only-documents/spec.md (its Clarifications, session 2026-09-29: the questions on where the kind belongs, its default and whether it is frozen; the two on acceptances are in FS-007)
- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/011-declared-documents/decisions.md (all of it: the opening, the reading it is written to, D1 to D5 and the design review)
- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/011-declared-documents/spec.md (its Clarifications, session 2026-10-20, every question and answer)
- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/005-announcing-a-version-published/decisions.md (D2, a removed publisher's account; its opening repeats 001's)
- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/005-announcing-a-version-published/spec.md (its Clarifications, session 2026-09-24: the question on what a version says once its publisher's account is removed)
- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/006-documents-readable-as-pages/decisions.md (D1 and D2, the slug; its opening repeats 001's)
- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/006-documents-readable-as-pages/spec.md (its Clarifications, session 2026-09-26: the questions on whether a slug can change and whether upgrading gives existing documents one)
- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/008-agreed-documents-in-account-area/decisions.md (D3, the reserved slug)

Each section below keeps its own numbers. A D-number, and an FR-, SC- or US-number, belongs to the old specification named in its section's "From" line; a T-number names a task in that specification's task list, and a code such as ARCH-001, SEC-001, SPEC-001 or DR-002 names a finding of the design review recorded in that specification. The old specifications are named by their numbers: 001 (legal documents kept as versioned records), 007 (documents that are read but never agreed to) and 011 (declaring the documents a site links to), all three now FS-001, and the shares taken from 005 (announcing that a version was published: the publisher kept on the version), 006 (documents readable as pages: the slug) and 008 (what a person agreed to, in the account area: the reserved slugs), whose other material is in FS-006, FS-004 and FS-009. Where the text names an old specification in its "FS-0NN" form and means a subject the package has now, it carries the new number of the specification that holds that subject; where it means the old specification itself, the prefix is dropped. In 001's research, R1 to R6 name its own sections; every other R-number ("R2", "R5", "R10") is an item of `docs/ROADMAP.md`. An "Article" is an article of `CONSTITUTION.md`. A file the text names beside it (`spec.md`, `plan.md`, `tasks.md`, `sketch.md`) belonged to the old specification's own folder. Issue and pull request numbers are this repository's: #4, #65 and #112 are the issues 001, 007 and 011 were written for, and #5 is the issue for the screens where a version is written and published (FS-002). File and line references point at the code as it stood when each section was written.

## How these decisions were taken

From 001.

Rationale too long to sit inside `spec.md`, and the record of every ambiguity resolved without
escalating it. Each entry names what was unclear, what was chosen, and why the choice is
defensible.

From 005 and 006.

Their opening paragraphs repeat 001's, above, word for word, and are kept once.

From 007.

Rationale too long to sit inside `spec.md`, and the record of every ambiguity resolved without
escalating it. Each entry names what was unclear, what was chosen, and why the choice is
defensible. The five rulings made while specifying are in `spec.md` under *Clarifications*.

From 011.

Rationale too long to sit inside `spec.md`, and the record of each ambiguity resolved without
escalating it. Each entry names what was unclear, what was chosen and why the choice is
defensible.

### The reading this specification is written to

A developer lists the documents the site links to in the project's settings, by slug and name.
Migrating creates any that are missing, with no version, so every environment has them and whoever
manages the documents finds them in the admin. A declared document's slug is fixed from the start.
Its name is a starting value, and its kind and enforcement are never declared. Undeclared documents
are unchanged.

## Documents and their versions

From 001.

### Clarification, session 2026-09-21

- **Q**: Can a document be retired or removed once it exists? → **A**: No. This feature offers no
  retirement, and a document with published versions cannot be deleted at all (FR-014). Retirement
  appears in no roadmap item, and adding it later would add to this model rather than change it.

### D1 — No retirement of a document

**Ambiguous**: a site drops a document it no longer offers, for instance a user agreement that has
been folded into the terms. Nothing in the roadmap says what happens to it.

**Chosen**: documents are not retired in this feature, and a document with published versions
cannot be deleted at all.

**Why defensible**: no roadmap item from R1 to R11 asks for it, so building it now is speculative.
The absence is also safe in the direction that matters: the failure mode of having no retirement is
a longer list of documents, while the failure mode of having retirement is a route that could take
published wording out of reach of somebody entitled to read it. If retirement arrives later it adds
a state to the document rather than changing anything specified here.

One consequence worth naming: `CONTEXT.md` has no word for a document that is no longer offered,
and both *archived* and *retired* sit on the avoid list under **Superseded**. Whoever specifies
retirement picks the word then.

**ADR:** none — scope, not architecture. `spec.md` already carries the absence as a requirement, and adding retirement later adds a state to the document rather than overturning anything here.

## Version order and numbering

From 001.

### Clarification, session 2026-09-21

- **Q**: Is a version's order assigned by the package or chosen by its author, and does a version
  carry a human-readable label such as "v2.1"? → **A**: The package assigns the order (FR-003). No
  author-supplied label in this feature. A label was considered and left out, because the existing
  packages in this space show what happens when an author-supplied number does not order anything.

### D2 — The package assigns version order, and there is no author-supplied label

**Ambiguous**: whether an author names a version ("v2.1", "January 2026 revision") and whether that
name has anything to do with ordering.

**Chosen**: order belongs to the package. No author-supplied label exists in this feature.

**Why defensible**: `django-termsandconditions` carries a `version_number` field that authors fill
in while the version actually in force is computed from a separate date field, so the number orders
nothing and can disagree with reality. Two sources of truth for ordering is the specific defect
worth avoiding. A human-readable label was raised and left out because it has no consumer yet.
Support staff and complaint responses need one, so it is likely to arrive with R10, where the
people needing it appear.

**ADR:** none — scope. That the package assigns version order is a requirement in `spec.md`, and the absence of an author-supplied label is a decision not to build something rather than a shape others inherit.

### D12 — proving the numbering collision needs bypassing `save()`, not calling it

**Decision**: `TestVersion::test_number_cannot_collide_within_a_document` forces the
collision with `Version.objects.bulk_create([Version(document=..., number=1, ...)])`
rather than constructing a second `Version` and calling `.save()` on it.

**Why**: `Version.save()` always overwrites `number` with `max+1` on insert (D2 — the
package assigns it, not the caller), so a second `save()` call would never collide; it
would just get the next number. `bulk_create()` inserts rows without calling each
instance's `save()`, which is the only route in this story that reaches the table with a
caller-supplied number still intact — and that is what exercises
`unique_version_number_per_document` rather than the `save()` logic.

**Revisit if**: a future story adds another write path that bypasses `save()` (a
management command, a bulk import) — that path needs the same collision test, because
`save()`'s auto-assignment cannot protect it.

**ADR:** none — test construction, sealed inside one test. Nothing outside it inherits the choice.

### D14 — `Version`'s partial constraints match `Status` values as string literals, not the enum

**Decision**: `one_current_version_per_document` and `version_status_agrees_with_published_at`
write `status="draft"` / `status="current"` directly rather than `Status.DRAFT` /
`Status.CURRENT`.

**Why**: both constraints are declared inside `Version.Meta`, a nested class. A nested class's
body does not see names bound in its enclosing class's body — that scoping rule is Python's, not
Django's — so `Status` (bound in `Version`'s body, one level up) is not a name `Meta`'s body can
resolve; referencing it raises `NameError` at class-definition time. The values are stable
(`Status` is this story's own new enum, not sourced from elsewhere), so the literal is written
once, at the point Python's scoping forces it, rather than routed around with a forward-reference
trick.

**Revisit if**: a `Status` value's string ever changes — both constraints need updating by hand,
since nothing ties them to the enum.

**ADR:** none — a Python scoping detail local to one class body, and the code carries the comment explaining it at the point it matters.

## Publishing

From 001.

### Clarifications, session 2026-09-21

- **Q**: Does publishing take effect immediately, or can it be dated for the future? → **A**:
  Immediately. Scheduled publication is not in this feature and not in the roadmap.
- **Q**: Can the version in force be rolled back to an earlier published version? → **A**: No.
  Restoring earlier wording means publishing it again as a new version (SC-007). A rollback would
  make publishing two-way, which contradicts FR-009.

### D3 — Publication takes effect immediately

**Ambiguous**: whether a version can be prepared now and dated to take effect later, which is how
`django-termsandconditions` works and a recognisable need for a policy with a notice period.

**Chosen**: publishing takes effect the moment it happens.

**Why defensible**: a scheduled publish means the version in force is computed from a clock rather
than stored, which makes "which version was in force at the instant this person agreed" a
calculation rather than a fact. That calculation is exactly what the evidence property cannot
afford. It also weakens publishing as a deliberate act, which issue #5 depends on. A site needing a
notice period can publish on the day, and a later feature can add scheduling as a queued act that
still resolves to a stored state.

**ADR:** docs/adr/0001-publication-takes-effect-immediately.md

### D4 — No rollback to an earlier published version

**Ambiguous**: whether a bad publish can be undone by making the previous version current again.

**Chosen**: no. Restoring earlier wording means publishing that wording again as a new version.

**Why defensible**: a rollback makes publishing two-way and breaks the one-way rule the package
exists to provide. It also destroys the history: a document whose current version moves backwards
has no honest answer to "what was in force in March". Republishing the old wording costs one
version and leaves a truthful record of what happened.

**ADR:** none — the requirement owns it. `spec.md` states there is no reverse operation and a test asserts the absence by name, so nothing downstream inherits a choice this entry made.

### D7 — Empty rendered output is refused at publication

**Ambiguous**: what happens when authored markup produces nothing, for instance a version whose
entire body is a comment.

**Chosen**: publication is refused.

**Why defensible**: an empty document in force is indistinguishable from a bug, and the alternative
is a site with a privacy policy page showing nothing while acceptance records accumulate against
it. Refusing at publication is the cheap moment to catch it, and it cannot be caught later because
a published version cannot be corrected.

**ADR:** none — the requirement owns it. Refusing an empty publication is stated in `spec.md` and covered by a test. This entry records why it is refused rather than a shape others build on.

### D15 — `publish()` does not translate a constraint `IntegrityError` into `PublishError`

**Decision**: `plan.md`'s Publishing section describes an `IntegrityError` from the partial
unique index being translated into `PublishError` inside `publish()`. This story does not build
that translation.

**Why**: no acceptance criterion of a US2 task exercises it, and on every backend the
row lock `publish()` takes serialises the ordinary path before the index is ever reached — the
index only fires on a route that bypasses `publish()` entirely (T025's own test does exactly
that, directly, not through `publish()`). Adding a catch clause with no test behind it is the
kind of untested capability that incremental delivery asks not to build.

**Revisit if**: a later story finds a real path that reaches the constraint through `publish()`
itself (for instance, a host project running without the row lock's guarantee) — then the
translation earns a test and belongs with it.

**ADR:** none — declining to build a translation with no test behind it. `publish()`'s surface is unchanged, so nothing downstream inherits it.

## One version in force

From 001.

### D11 — On MySQL, the row lock holds FR-007 alone, and that is recorded rather than assumed

**Ambiguous**: the plan holds "at most one version in force" with a partial unique index and treats
it as the guarantee. Partial indexes are not universal.

**Chosen**: both mechanisms ship — the partial unique constraint and a `select_for_update()` row
lock inside `publish()`'s transaction — and which one carries depends on the backend the host
project runs.

| Backend | Partial unique index | Row lock |
|---|---|---|
| SQLite | enforced | ignored, and unnecessary: writers already serialise |
| PostgreSQL | enforced | real |
| MySQL / MariaDB | **not created** | real, and the only thing holding the rule |

**Why defensible**: MySQL and MariaDB support neither partial indexes nor a filtered unique
constraint, and Django does not fail when asked for one — it raises system check `models.W036` and
omits the constraint (`django/db/backends/mysql/features.py:45`,
`django/db/models/constraints.py:392-405`). Removing the constraint to make every backend behave
alike would give up a real database guarantee on the two backends that can provide it, to buy
nothing. Keeping it and saying nothing would leave a MySQL-backed project believing in a guarantee
it does not have. So both ship and the difference is written down.

What a MySQL-backed host project loses is the backstop, not the behaviour: the lock serialises
publishes through `publish()`, which is the only route this package offers, so two concurrent
publishes still leave exactly one version in force. What it does not survive is a write that reaches
the table by another road entirely — raw SQL, a second application, a bulk load. That is out of
reach on every backend, and one backend fewer has a net to catch it.

This repository's tests run on SQLite, which is where the constraint is exercised. Nothing here is
verified on MySQL, because nothing in this organisation runs MySQL; that is why this entry says what
is promised rather than the test suite implying it.

**ADR:** docs/adr/0005-one-version-in-force-is-held-by-two-mechanisms.md

## Immutability and deletion

From 001.

### D6 — Deleting a document that has published versions is refused

**Ambiguous**: the constitution forbids editing a published version but says nothing about deleting
the document above it, which would take the versions with it.

**Chosen**: the package offers no way to delete a published version, and no way to delete a
document holding any.

**Why defensible**: an immutability rule with a cascade underneath it is not an immutability rule.
This closes the loophole rather than adding a policy, and it follows from Article XI rather than
extending it. A document created by mistake and never published can still be deleted, because
nothing has been put in front of anybody.

**ADR:** none — the rule is a requirement in `spec.md`, and the mechanism that holds it graduated separately as docs/adr/0002-document-deletion-is-refused-by-the-foreign-key.md.

### D8 — A document holding any version cannot be deleted, not only one holding published versions

**Ambiguous**: D6 settled that a document with published versions cannot be deleted and that a
document created by mistake and never published still can. It did not settle how, and the two
available mechanisms differ in what they protect.

**Chosen**: the version's foreign key to its document uses `on_delete=PROTECT`. A document holding
any version at all — draft or published — refuses deletion. A document created by mistake is
deleted by discarding its drafts first, which FR-005 already allows, and then deleting it.

**Why defensible**: the alternative is `CASCADE` plus an override on `Document.delete()` and
another on the queryset's `delete()`, because `QuerySet.delete()` never calls `Model.delete()`. That
is two overrides and a third route — a cascade reaching the document from somewhere else — that
neither of them covers. `PROTECT` is enforced by Django's deletion collector on every route
including that third one, and it is part of the field rather than of the model class, so the
historical model inside a migration carries it too.

The cost is one extra step for a case that should be rare: deleting a document that still holds a
draft. The benefit is that the route which destroys published wording does not exist to be missed.
The two failure modes are not comparable — one is mild inconvenience, the other is the loss of the
evidence this package exists to keep.

**ADR:** docs/adr/0002-document-deletion-is-refused-by-the-foreign-key.md

### D10 — One route stays open, and it is one this package writes rather than offers

**Ambiguous**: FR-011 requires the rule to live with the data rather than with any one caller, and
names data migrations the package ships. Django's historical models are rebuilt from migration
state and do not carry a model's custom `save()`, so no model-layer guard can reach them.

**Chosen**: the manager is declared `use_in_migrations`, which closes the bulk routes inside a
migration. The one remaining route — a shipped data migration calling `save()` on a historical
instance — is closed by not writing one, and a test asserts no shipped migration writes to a
published version.

**Why defensible**: the route that remains is not a route the package offers anybody. It is
available only to code inside this repository, written by the people who set the rule, reviewed like
any other code and now covered by a test that fails if someone writes one. Closing it properly means
shipping database triggers, which means maintaining the DDL in three dialects and having no answer
for whatever backend a host project brings. The residue is named here rather than left for somebody
to discover, because an immutability claim with an unstated exception is worse than a stated one.

**ADR:** docs/adr/0004-migrations-are-the-one-route-immutability-cannot-close.md

### D16 — `use_in_migrations = True` landed with the manager, not with its test

**Decision**: `VersionManager.use_in_migrations = True` was written as part of T031's commit,
alongside the manager and queryset it belongs to, rather than held back for T032 as `tasks.md`
lists it. T032's own commit is the test alone, and it is green from the moment it is written.

**Why**: the attribute is one line on the same class T031 was already introducing; splitting a
single class definition across two commits to keep the red/green boundary exactly on the task
line would have meant an incomplete `VersionManager` sitting in the tree between T031 and T032,
which is a worse state than the test arriving already green.

**What the tests cover**: `test_historical_version_model_uses_this_packages_manager` reads the
manager off migration state, and migration `0004` records it there permanently. Take
`use_in_migrations` off the class and that test stays green. Only `makemigrations --check` goes
red, because the autodetector then wants the manager taken back out of state. The declaration
therefore gets its own assertion on the class,
`test_the_manager_is_declared_for_use_in_migrations`, confirmed red with the attribute removed
and green with it restored. The two tests answer different questions: one that the declaration
is there, one that a historical model ends up holding the manager.

**Revisit if**: a later story's task split assumes T032 introduces new model behaviour rather
than only the test for it.

**ADR:** none — commit sequencing within one story. The behaviour it concerns is covered by two tests and carries no consequence past this branch.

### D17 — the US-3 flag on `tests/test_models.py` from the check for weakened tests is an import block, not a weakened test

**Decision**: the check that flags a changed pre-existing test file, run over US-3's commits, flags `tests/test_models.py` as a modified
pre-existing test file. Accepted as clean.

**Why**: the flag is raised per file, and every removed line in the range is an import line that
US-3 rewrote to bring in `connection`, `transaction`, `MigrationLoader`, `ProtectedError`,
`PublishedVersionError`, `VersionManager` and `DocumentFactory`. All eighteen test functions
present before US-3 are present afterwards, byte-for-byte, and US-3 only appends a new
`TestImmutability` class below them.

**Revisit if**: a later story's flag on the same file covers a range where a test body, and not
only the import block, differs.

**ADR:** none — a triage record of that check for one commit range, not a rule.

## Refusals raise package exceptions

From 001.

### D9 — Refusals raise package exceptions, not `ValidationError`

**Ambiguous**: Django's house style for a rejected write is `ValidationError`, and a later feature
will present these refusals in a form, which is what `ValidationError` is built for.

**Chosen**: two exception classes of this package's own — `PublishedVersionError` for an attempt to
change or delete a published version, `PublishError` for a publication refused.

**Why defensible**: `ValidationError` means "this input was not acceptable, tell the person and let
them try again". Neither of these is that. An attempt to rewrite published wording is a breach of
the invariant the package exists to hold, and a caller that catches `ValidationError` broadly —
which form and admin code does by design — would swallow it into a field error, which is the silent
discard FR-012 exists to forbid. Issue #5 builds the authoring screens and can translate either
exception into a form error deliberately, at the one layer where a person is actually being asked
to fix something.

**ADR:** docs/adr/0003-refusals-raise-package-exceptions.md

From 011.

### D5 — A declared slug refuses with its own exception

**ADR:** none — follows ADR 0003, which already has every refusal raise a package exception.

## Rendering at publication

From 001.

### D18 — `TestMarkdownRenderer` and `TestRendererSetting` were written together, in one file, one commit

**Decision**: both test classes for `tests/test_rendering.py` were authored in T040's commit,
even though the task list assigns `TestMarkdownRenderer` to T040 and `TestRendererSetting` to T043.
`TestMarkdownRenderer` could not be run standalone between T040 and T043: the single `from
mvp_compliance.rendering import MarkdownRenderer, get_renderer` import line fails to collect the
whole module until `get_renderer` exists, exactly as `tests/test_models.py` importing both
`Document` and `Version` would if either were missing.

**Why**: the task list itself places both test classes in the same file, so the coupling is inherent
to the task split, not introduced by how the tests were written. T042 (`MarkdownRenderer`) was
verified instead by a manual script running every assertion in `TestMarkdownRenderer` directly
against `MarkdownRenderer().render()` — recorded when T042 was done — rather than by
a `pytest` run, since no `pytest` run of that test could succeed in isolation at that point. This
mirrors T041/T042's own documented reason for landing adjacent tasks that are not independently
green: `pyproject.toml`'s dependency declarations for `markdown` and `nh3` fail `deptry` until
`rendering.py` imports them, by the task list's own design.

**Revisit if**: a later story's task list splits two tests across two files instead of one, or a task
list separates a class and its dependency into non-adjacent tasks — either removes the coupling
this decision is about.

**ADR:** none — test file layout within one story, sealed inside the test module.

### D19 — `nh3.clean()` is called with `link_rel=None`

**Decision**: `MarkdownRenderer.render()` passes `link_rel=None` to `nh3.clean()`.

**Why**: `nh3.clean()`'s default `link_rel="noopener noreferrer"` adds a `rel` attribute to every
`<a>` tag regardless of the `attributes` argument passed in. plan.md's Rendering section declares
`allowed_attributes` as an explicit set including `{"a": {"href", "title"}}` and nothing about
`rel`; T040's test asserts a link renders as exactly `<a href="https://example.com">a link</a>`.
Without `link_rel=None`, that assertion failed on the first run with an unexpected `rel="noopener
noreferrer"` on the tag — not a bug in the test or the allow list, but `nh3` adding an attribute
outside the ones this renderer declares.

**What makes it safe**: `rel="noopener noreferrer"` protects a link that opens a new browsing
context, and `target` is not an attribute this renderer allows, so a rendered link cannot open
one. That is the whole of the argument, and it holds only as long as `target` stays out of the
allow list — so `test_a_link_cannot_open_a_new_browsing_context` asserts it, confirmed failing
with `target` added and passing with it removed.

**What is given up with it**: `noreferrer` also suppresses the `Referer` header on an ordinary
same-tab navigation, which has nothing to do with `target`, and that half goes too. The header
it would have suppressed names the compliance page the reader was on, which is a public page
whose whole purpose is to be read. A site that does not want even that leaking sets a referrer
policy for itself, which is a decision about the site rather than about this package's allow
list.

**Revisit if**: a later story wants `rel` on rendered links (for instance, `noopener` on links a
reader might open from published content) — set `link_rel` explicitly rather than relying on
`nh3`'s default, and add it to `allowed_attributes` so the allow list stays the single source of
truth for what a tag may carry.

**ADR:** none — local to the renderer. The reasoning lives in the class where it applies, and a test fails if the condition that makes it safe stops holding.

### D20 — migration `0005` was generated with the first task that needed it and committed with the migration task

**Decision**: `poetry run python manage.py makemigrations mvp_compliance` was run once, during
T044, to generate `mvp_compliance/migrations/0005_...py` — without it, the `html` column doesn't
exist in the test database and T044's own tests can't run. The generated file was left uncommitted
(and therefore untracked, not staged) through T045–T047, and committed only at T048, under that
task's own commit.

**Why**: T045 (the empty-output refusal) and T047 (`html` joining `PUBLISHED_FROZEN_FIELDS`) are
both pure Python behaviour changes — neither touches a model field or constraint, so neither needed
a new migration, and running `makemigrations` again at T048 produced "No changes detected",
confirming the file generated at T044 already covered the whole story's schema change. Generating
the migration early (to make T044 verifiable at all) and committing it late (to keep the migration
task, T048, meaningful as its own commit with its own acceptance check —
`makemigrations --check --dry-run` clean — rather than an empty no-op) keeps both the task list's
boundaries and the tree's actual runnability intact.

**Revisit if**: a later story in this feature adds a task between a model-changing task and its
migration task that itself changes the model — the deferred-commit approach only holds because
nothing did here.

**ADR:** none — which commit a generated file rode in on. No consequence past this branch.

## Retrieval

From 001.

### D21 — `VersionManager` forwards `published()`/`drafts()`/`current()` explicitly, rather than being built with `Manager.from_queryset()`

**Decision**: `VersionManager` keeps its existing `get_queryset()` override and gains three thin
methods — `published()`, `drafts()`, `current()` — each returning `self.get_queryset().<method>()`.
`Manager.from_queryset(VersionQuerySet)` was tried first and rejected.

**Why**: a bare `get_queryset()` override does not forward a queryset's own methods onto the
manager, and `document.versions` is a related manager built from `VersionManager`, so
`document.versions.published()` raised `AttributeError: 'RelatedManager' object has no attribute
'published'` before this change (T050, observed). `Manager.from_queryset(VersionQuerySet)` as
`VersionManager`'s base class does forward the methods, but mypy refuses it outright:

```
mvp_compliance/models.py:89: error: Unsupported dynamic base class "models.Manager.from_queryset"  [misc]
Found 1 error in 1 file (checked 5 source files)
```

`from_queryset()` builds its return value at runtime, so mypy has no static class to check against
— there is no type annotation that makes this pass; the base class itself is what is rejected.
Silencing it with `# type: ignore[misc]` was available but not taken: it would suppress mypy's
view of every method the manager gains this way, not just this one dynamic base, which is a wider
loss of type-checking than three named methods cost to write out.

**What makes it safe**: each forwarding method is a one-line delegation with its own return type
annotation (`VersionQuerySet`), so mypy checks the manager's public surface the same way it checks
everything else in this file — confirmed clean, `Success: no issues found in 5 source files`. T050
covers all three routes: `document.versions.published()`, and the current-version query that
`Document.current` sits on top of.

**Revisit if**: `VersionQuerySet` gains a fourth method a related manager needs to expose — add the
same one-line forward rather than switching to `from_queryset()`, since the mypy rejection is
structural to that API and does not change with the method count.

**ADR:** docs/adr/0006-version-manager-forwards-queryset-methods-explicitly.md

## What the first feature left to others

From 001.

### Clarification, session 2026-09-21

- **Q**: Does this feature provide any admin, form, view or address? → **A**: No. Its whole surface
  is the model layer, exercised by tests. The authoring screens are issue #5 and the public pages
  are R2.

### D5 — No screens, no addresses

**Ambiguous**: whether a model-layer feature registers anything in the admin, given that without a
surface nobody can exercise it by hand.

**Chosen**: nothing. No admin, no forms, no views, no URLs.

**Why defensible**: the authoring surface is issue #5 and the reading surface is R2, both of which
follow immediately. An admin registration here would be written to be replaced, and the throwaway
version is the one that tends to survive. Tests exercise the rules, and they are the right consumer
for a feature whose entire value is a set of invariants.

**ADR:** none — scope for this feature only. The authoring and reading surfaces are separate features, and a test holds the absence in the meantime.

### D13 — docs/models.md written even though it is not in the story's file scope

**Decision**: added `docs/models.md`, documenting `Document` and `Version`, though the
story's scope list names only `mvp_compliance/models.py`, `mvp_compliance/migrations/`,
and the listed test files.

**Why**: the documentation check (run once, at the end of the story) failed on
undocumented names: two new public names with no page describing them. The project's
working rules are explicit that new public surface with no page at all is a page
written in the story it belongs to, unless the story's instructions say otherwise — they
are silent on documentation, not opposed to it, and the check fails without the page.

**Revisit if**: a later story finds `docs/models.md` a better fit merged into a larger
page (e.g. once publishing and rendering land) — nothing here is meant to be the final
shape of the package's documentation.

**ADR:** none — a scope note about which story wrote which page, not a rule anyone abides by.

### D22 — The README and CHANGELOG tasks also fixed their stale scaffold banners, and the README task added a Retrieval section to `docs/models.md`

**Decision**: T055's text in the task list is "README — the model surface, the one setting, and what this
feature does and does not provide". Doing that meant replacing the README's `> **Status: 0.0.1,
scaffold only** ... No models ... have been built yet` banner and the CHANGELOG's `## [Unreleased]`
prose ("Initial scaffold ... No models ... yet"), both unchanged since the initial scaffold commit
and both false since US-1 landed `Document` and `Version`. T055 also added a `### Retrieval`
section to `docs/models.md`, outside the task's named files.

**Why**: writing an accurate "the models are X" section directly beneath a banner claiming no
models exist is not documentation, it is a contradiction on one page — the reader has no way to
know which claim to believe. `docs/models.md` follows D13's precedent exactly: new public surface
(`published()`, `drafts()`, `current()`, `Document.current`) gets a page in the story that adds it,
and the documentation check is where that would otherwise fail.

**What makes it safe**: both banner rewrites are narrowly scoped to the false claim itself — the
README's "Scope & philosophy" section and the CHANGELOG's format/header lines are untouched. Every
code example added to README.md and docs/models.md was run against this branch in a throwaway
script using a real test database, the same method D13's page used.

**Revisit if**: a later story wants the README status line to say more than "early development" —
nothing here is meant to be the last word on it, only an accurate one.

**ADR:** none — a scope note about two stale banners and one extra page, not a rule anyone abides by.

## The publisher

From 005.

### Clarification, session 2026-09-24

- **Q**: What does a version say about its publisher once their account is removed? → **A**: That it
  was published by an account since removed, which differs from having no publisher recorded
  (FR-013). It holds nothing that names the person (FR-014), for the reason in ADR 0014: what is
  kept about a removed account is the host project's decision.

### D2 — A removed publisher's account leaves a trace, not a name

**Ambiguous**: the issue asks for who published a version. It says nothing about what the record
says once that person's account is removed, and the two easy answers both have a problem.
Removing the version with the account is impossible, because a published version is permanent.
Clearing the link leaves the version looking exactly like one published from code with no person
behind it.

**Chosen**: the version keeps enough to say "published by an account since removed" and nothing
that names the person (FR-013, FR-014).

**Why defensible**: it is the choice the package already made for acceptances in ADR 0008 and
ADR 0014. A record that can no longer say whether a person stood behind a publication has lost the
fact it exists to hold. A name or an email address kept about somebody whose account was removed
is the host project's decision to make, not the package's. A project that keeps its own record of
who an account belonged to can still answer "who was it?" from the identifier left behind.

**ADR:** none — applies ADR 0008 and ADR 0014 to the publisher; no new decision

## The kind

From 007.

### Clarifications, session 2026-09-29

- **Q**: Does the kind belong to the document or to each version? → **A**: The document (FR-001).
  Whether people agree to a text depends on what the text is for, not on one wording of it. A kind
  per version would let a document's page switch between asking and not asking with each rewording,
  and "still has to accept" would have to be answered version by version.
- **Q**: What kind is a document when nobody chooses? → **A**: A document people agree to (FR-002).
  That is how every document behaves today, so nothing changes for a site that never uses notices.
  The documents most sites publish first, a privacy policy and terms, are agreed to.
- **Q**: Is the kind frozen once a version is published, like the slug? → **A**: No (FR-007). The slug
  is frozen because links depend on it. Nothing depends on the kind except the question of who still
  has to accept, which is about the future. Acceptances already recorded are never touched, so
  correcting the kind loses no evidence. A kind that could never be corrected would leave a
  misconfigured impressum outstanding for every user for good.

### D1 — The kind is a two-valued choice field, not a boolean

**Ambiguous**: "a document people agree to, or a notice" could be stored as `is_notice`, a boolean,
or as a `kind` field with two named values.

**Chosen**: `Document.kind`, a `CharField` with `Document.Kind.AGREED` ("agreed", *Agreed to*) and
`Document.Kind.NOTICE` ("notice", *Notice*), defaulting to `AGREED`.

**Why defensible**: the spec's own vocabulary is "its kind", and FR-009 asks the admin to show the
kind. A choice field shows it in words in the list column and the form without a display method,
and code that reads it (`kind == Document.Kind.NOTICE`) says what it means. The cost over a boolean
is nothing: one column either way.

**Revisit if**: a third kind is ever wanted. It would be a value, not a new field.

**ADR:** none — local to this model; the field and its values are documented in `docs/models.md`.

### D2 — `kind` is not indexed

**Ambiguous**: Article IX asks that a field with a plausible filter path be indexed, and
`outstanding_for()` filters on `kind`.

**Chosen**: no index.

**Why defensible**: the column has two values and the table holds tens of rows, one per legal text a
site publishes. The query that filters on it already reads the documents table in full for the
version join, and no planner would choose a two-valued index over that. An index would cost a write
on every document save for no read it could speed up.

**Revisit if**: a site's documents table grows to thousands of rows, which nothing in the spec or
the roadmap anticipates.

**ADR:** none — a sizing call about one column, recorded here as Article IX asks.

### D5 — Three existing tests gain the new field

**Ambiguous**: adding `kind` changed three tests written before it existed.
`TestDocument::test_document_holds_no_wording` asserts the document's exact field set, and two tests
in `TestDocumentSlugInTheAdmin` post the change form with only a name and a slug. The form now has
a required `kind` select, so a browser always posts it, but these hand-built posts did not.
Changing a test this feature did not write is normally refused.

**Chosen**: authorised when US-1 was accepted. The field-set assertion lists `kind`,
and the two posts carry `"kind": "agreed"`. No assertion was changed or weakened.

**Why defensible**: each test still proves what it was written to prove: that a document holds no
wording, and how the slug behaves before and after publication. The edits only bring each test's
inputs up to date with the document as it now is. Weakening them, for example by making `kind`
optional on the form, would change behaviour to suit a test.

**ADR:** none — a test maintenance ruling local to this feature.

### D6 — R5 stays open on the roadmap

**Ambiguous**: the automatic roadmap update marked R5 delivered, because #65 is the only issue filed under R5.
The spec says this feature is one part of R5: per-document enforcement and applying the check across
the site are the rest of it and have no issues yet.

**Chosen**: R5's status line stays `feature`. R2 and R3, which the same update marked delivered from
the old specifications 001 to 006, keep the delivered status, with their roadmap entries rewritten in the delivered form.

**Why defensible**: a roadmap line reading "delivered" for an item whose main deliverable, enforcement,
is not built would tell the next planner there is nothing left to do. The update derives delivery from
the issues filed so far, and that derivation is only as complete as the decomposition.

**Revisit if**: R5 is decomposed into the rest of its issues. The update will then derive its status
correctly.

**ADR:** none — a roadmap bookkeeping correction, not an architectural decision.

## The slug

From 006.

### Clarifications, session 2026-09-26

- **Q**: Can a document's slug change? → **A**: Until the document's first version is published,
  yes. After that, never (FR-017). No address exists before publication, so nobody can have linked
  to it, and correcting a typo in the slug costs nothing. After publication the address is the
  whole point, and a changed slug breaks every footer link and every link already sent to someone.
- **Q**: Does upgrading need to give existing documents a slug? → **A**: No. Nothing has been
  released and no site uses the package, so there are no existing documents to carry forward.
  Development databases are updated by hand. Maintainer's ruling at the specification review.

### D1 — A document's address comes from a slug, not its name

**Ambiguous**: the issue asks for an address that keeps working, and a document today has only a
name. The name is the obvious thing to build an address from.

**Chosen**: each document gains a slug, suggested from its name, editable until the document's first
version is published and fixed from then on (FR-015 to FR-017). The name stays editable for ever.

**Why defensible**: names get reworded. "Terms" becomes "Terms of use", and a privacy policy gets
renamed when a site adds a second one for a different audience. An address built from the name
would break every footer link and every link already sent to somebody at exactly that moment, which
is the failure the issue exists to prevent. Freezing at first publication rather than at creation
lets a typo be fixed while it costs nothing, because no address is served until something is
published. This follows the same rule as the rest of the package: what has been published is not
changed.

**ADR:** docs/adr/0019-a-documents-address-is-fixed-once-a-version-is-published.md

### D2 — The existing document tests gain a slug

**Ambiguous**: adding a unique, required slug means every test that creates a document inline
without one now fails on the second document, because an unset slug is the empty string and two
empty strings collide. Changing a test this feature did not write is normally refused.

**Chosen**: the inline creations in `tests/test_models.py::TestDocument` each get a distinct slug,
with no assertion changed. `test_duplicate_name_is_refused` gives its second document a different
slug, so that it keeps proving the name constraint rather than passing on the slug one. `test_document_holds_no_wording` lists the document's fields, so its expected set gains `slug`; what it proves, that a document holds no wording, is unchanged.

**Why defensible**: the tests are rewritten only to supply a value the model now requires. What
they assert is unchanged, and the one test whose meaning a shared slug would have silently changed
is adjusted so that it still tests what its name says. Found by the design review (SPEC-001).

**ADR:** none — a local test adjustment, nothing downstream inherits it.

From 008.

### D3 — The list's address is `agreed/`, and the slug is refused by a field validator

**Ambiguous**: FR-014 asks that no document may take the list's address, without naming the address
or where the refusal lives.

**Chosen**: `agreed/` beside the document pages, listed ahead of the slug route.
`Document.RESERVED_SLUGS` holds the segment, and a validator on `Document.slug` refuses it with the
code `reserved`.

**Why defensible**: a slug is already validated by a field validator, so the admin refuses a
reserved slug in the same place and the same way as an upper-case one. Route order alone guarantees
the address never answers with a document, including for a document created from code.

**Revisit if**: the package gains more fixed addresses beside the document pages. A prefix that no
slug can match would then be cheaper than a growing reserved set.

**ADR:** none — local to one field and one route; the reserved slug is documented in `docs/models.md`.

## Declared documents

From 011.

### Clarifications, session 2026-10-20

- **Q**: Does a declaration set whether a document is agreed to or a notice, or whether it is
  enforced? → **A**: No (Scope, FR-003, FR-012). Both are for whoever manages the documents to
  decide, and the maintainer ruled that a developer should not dictate them. A declared impressum
  starts as a document people agree to, exactly as one created in the admin does today, and its
  editor makes it a notice before publishing it (US-2, scenario 3).
- **Q**: When are declared documents created: the first time something reads them, or when the
  database is migrated? → **A**: When the database is migrated (FR-002). Creating them on first read
  would write to the database while a page is being drawn, and the documents an editor sees would
  depend on which pages had been visited. Every environment, test databases included, is migrated
  already.
- **Q**: Is a declared document's slug fixed before its first version is published? → **A**: Yes
  (FR-011). ADR 0019 fixes a slug at first publication because that is when the first link to it
  can exist. A declaration is the developer saying that a link exists already.
- **Q**: What happens when a declared name already belongs to another document? → **A**: Migrating
  says so and creates no declared document (FR-008). Quietly skipping that one declaration would
  leave the code linking to a document that will never exist, which is the failure this feature
  removes.
- **Q**: Does changing a declared name rename the document? → **A**: No (FR-004, scenario 6). Once
  the document exists its name belongs to whoever manages the documents, so a later edit to the
  settings cannot undo a rename made in the admin.

### D1 — Declared in the settings, not as classes

**Ambiguous**: the idea that started this feature was a declarative class per document, carrying
methods that look the document up and give its address without raising when it does not exist.

**Chosen**: a setting naming each document's slug and name. Templates keep linking through the
address the pages already document.

**Why defensible**: a class would hold nothing a settings entry does not, and would need a base
class, a registry and discovery of the modules that hold the classes. A template would still have
to reach it by a string key. Article III rules out a wrapper layer with no second use. The address
already never raises: it is built from the slug without reading the database, and it always shows
the version in force. django-dynamic-preferences shows where per-item classes lead: an
autodiscovered module and a management command to reconcile the rows with the classes.

**ADR:** docs/adr/0026-a-project-declares-the-documents-it-links-to-in-a-setting.md

### D2 — Created when the database is migrated

**Ambiguous**: whether a declaration creates anything in the database at all, and if so when.

**Chosen**: migrating creates each missing declared document with no version, and never updates or
deletes one.

**Why defensible**: without a document in the database the declaration binds only the developer.
Whoever manages the documents could still create it under another slug, and nothing would notice.
The document carries no wording and no version, so it publishes nothing and claims nothing.
Django's own pattern for state that code declares is to create the missing rows after migrating
and leave existing ones alone: permissions from `Meta.permissions`, and the default site.

Other packages create the row the first time something reads it: django-constance,
django-dynamic-preferences, Wagtail's settings, django-solo, django CMS's static placeholders and
django-legaltext. That was rejected because drawing a page would write to the database, and which
documents an editor sees would depend on which pages had been visited.

**ADR:** docs/adr/0026-a-project-declares-the-documents-it-links-to-in-a-setting.md

### D3 — No template tag

**Ambiguous**: whether templates need a new way to reach a declared document.

**Chosen**: none. A template links with the address the pages already document.

**Why defensible**: the address works in every environment the moment the document is declared,
and leads to the version in force once one is published. A tag that hides a link until a version is
in force is a separate want, and nobody has asked for it yet.

**ADR:** docs/adr/0026-a-project-declares-the-documents-it-links-to-in-a-setting.md

### D4 — A conflicting declaration stops the run

**Ambiguous**: what to do when a declared name belongs to another document, or a declared slug is
one no document may have.

**Chosen**: migrating reports the declaration and what it conflicts with, and creates no declared
document in that run.

**Why defensible**: names are unique, so the document cannot be created as declared. Skipping it
quietly would leave the code linking to a document that will never exist. Creating the others and
skipping one would leave a database that half matches its settings.

**ADR:** none — the refusal on a conflict is stated in ADR 0026's decision; the rest is local to this feature.

### Design review

One review, three lenses, verdict approve, no critical or high finding. Remedies applied to the
plan and tasks:

- The admin appends `slug` to the read-only fields once, under one condition, not twice (ARCH-001).
- US-1 is built before US-2 (SPEC-001).
- The receiver reads and writes through `using` (ARCH-002).
- `bulk_create(update_conflicts=True)` is documented as unguarded, as for the published lock
  (SEC-001).
- T001 tests that publishing a declared document fills its address (SPEC-002).
- A name with surrounding whitespace is refused (ARCH-003).

ADR 0019's Decision is edited to read as the current rule in US-2.

**ADR:** none — the remedies are local to this feature's plan.

## Where the code differs

Checked against the code at the source commit. Each item names the material above that no longer matches, what the code does instead, and why where history shows it.

### Version order and numbering

- **A version is numbered when it is published, by year, not counted when it is saved** (001's clarification on who assigns the order; 001's D2; 001's D12, "`Version.save()` always overwrites `number` with `max+1` on insert" and its `number=1`). `Version.number` is a `CharField`, null for a draft and pending version. `Version.publish()` (`mvp_compliance/models.py`) sets it inside its locked block to the year of publication and the version's place among the document's versions published that year, such as `2026.2`, and `Version.save()` assigns nothing. The package still assigns the number and nobody supplies one. `Version.Meta.ordering` orders a document's versions by `published_at` with drafts last. The collision test `tests/test_models.py::TestVersion::test_number_cannot_collide_within_a_document` still inserts through `bulk_create()`, now with the published version's own number. Why: ADR 0018, so a document's published history has no gaps and the number says how old the wording is. Issue https://github.com/django-mvp/django-mvp-compliance/issues/220 reports that the year follows the active time zone rather than the site's.
- **The check constraint has a new name and holds more** (001's D14, `version_status_agrees_with_published_at`). It is `version_status_agrees_with_its_publication` in `Version.Meta.constraints`: a draft or pending version has no number, no publication time, no stored HTML and no publisher, and a current or superseded one has a number, a publication time and stored HTML. The `Status` values are still written as literals, for the reason D14 gives. `one_current_version_per_document` is unchanged.

### Publishing

- **Publishing refuses two more things than 001 names** (001's FR-010, D7 and D15). Besides a version that is already published and one whose output is empty, `Version.publish()` refuses a version whose stored row is no longer unpublished or differs from the instance it is called on (`Version.refuse_if_changed_since_read()`), and one that says exactly what the version in force says (`same_wording()`; why is FS-002's). Each raises `PublishError` before anything is written.
- **A version can be pending before it is published.** `publish()` accepts a draft or a pending version (`Version.UNPUBLISHED`). Locking for translation is FS-003's.
- **`publish()` still does not turn a constraint `IntegrityError` into `PublishError`** (001's D15). Issue https://github.com/django-mvp/django-mvp-compliance/issues/220 reports that two simultaneous publications on SQLite can end in a server error, and proposes either that translation or SQLite's immediate transaction mode.
- **The standing of a version is not guarded outside `publish()`** (001's D4, "no rollback"; FR-009). The package still offers no method that unpublishes or makes a superseded version current again, but `VersionQuerySet.update(status=...)` and `Version.save()` with a changed `status` are not refused. Issue https://github.com/django-mvp/django-mvp-compliance/issues/219 covers it.

### Immutability and deletion

- **Everything a published version carries is frozen, not only its wording** (001's R2 and D10, written about the wording; FR-013). `PUBLISHED_FROZEN_FIELDS` names `document`, `number`, `markdown`, `summary`, `html`, `published_at`, `publisher` and `publisher_subject`, and `PENDING_FROZEN_FIELDS` names `document`, `markdown` and `summary` for a pending version. Both are read by `Version.save()` (through `refuse_if_published_wording_changed()`) and `VersionQuerySet.update()`.
- **Two routes still get past the guards** (001's R2, "covers every route this package can reach"; D10). `Version.objects.bulk_create(..., update_conflicts=True)` can rewrite a published row, and `Version.delete()` reads the instance's status rather than the stored row. Issue https://github.com/django-mvp/django-mvp-compliance/issues/219 covers both.
- **The pre-release migrations were replaced by one initial migration** (001's D16, "migration `0004` records it there permanently"; D20, migration `0005`; 007's "The migration"). Pull request https://github.com/django-mvp/django-mvp-compliance/pull/84 replaced them with `mvp_compliance/migrations/0001_initial.py`, which creates `Document.kind`, `Version.html` and the publisher fields with the tables and records `VersionManager` in the model's managers. Later migrations are `0002_document_enforced.py`, `0003_version_summary.py` and `0004_pending_and_translation.py`. `tests/test_models.py::TestImmutability::test_the_manager_is_declared_for_use_in_migrations` and `::test_historical_version_model_uses_this_packages_manager` still hold D16's two questions apart.
- **The test that no shipped migration writes to a published version is broader** (001's R2 and D10). `tests/test_migrations.py::TestMigrationOperations::test_no_shipped_migration_uses_runpython_or_runsql` refuses any `RunPython` or `RunSQL` operation in a shipped migration, so no data migration can be written at all.

### Rendering at publication

- **The renderer also discards invisible characters, and its extension list is longer** (001's R4 and D19). `MarkdownRenderer` (`mvp_compliance/rendering.py`) renders with the `extra`, `sane_lists` and `smarty` extensions and, before rendering, removes the Unicode direction controls and the zero-width characters listed in `discarded_characters`. `link_rel=None` is still passed to `nh3.clean()`, and `tests/test_rendering.py::TestMarkdownRenderer::test_a_link_cannot_open_a_new_browsing_context` still holds the condition D19 rests on. Issue https://github.com/django-mvp/django-mvp-compliance/issues/223 reports what the allow list drops and which invisible characters get through.

### Retrieval

- **The version manager forwards more, and two queryset methods are not forwarded** (001's D21, three forwarding methods). `VersionManager` also forwards `pending()` and `missing_translation()`. `with_replaced_at()` and `since_last_accepted_by()` are on `VersionQuerySet` only, so `document.versions.with_replaced_at()` raises `AttributeError` unless a queryset method such as `published()` comes first. Issue https://github.com/django-mvp/django-mvp-compliance/issues/231 covers it. `Document` gained `DocumentManager` in the same shape, forwarding `in_force()`, `outstanding_for()` and `enforced_outstanding_for()`.

### What the first feature left to others

- **The package now has screens and addresses** (001's clarification on admin, forms, views and addresses; D5; 001's assumption that it ships no admin, forms, views or URLs). The admin is FS-002, the pages FS-004, and the package's other addresses are in FS-008, FS-009, FS-012 and FS-013. `Version.Meta.permissions` carries `publish_version` (FS-002), and `Document.Meta.permissions` carries `skip_agreement` (FS-008).
- **`docs/models.md` covers the whole data model** (001's D13 and D22, written when it covered `Document` and `Version` only). It now also covers `Translation` and `Acceptance`.

### The kind

- **The notice page reads the kind through the version lead** (007's "A version read through its document's related manager already knows its document", `DocumentView.get_version()` at `views.py:79`). `VersionLeadMixin.get_page_lead()` (`mvp_compliance/views.py`) leaves out the "Agreed on" line when `version.document.kind` is a notice, reading the version from `get_version()`, which `DocumentView` inherits from the same mixin.
- **R5's other parts were built** (007's D6). Enforcement per document and the site-wide check are FS-008. `docs/ROADMAP.md` still reads as it did; issue https://github.com/django-mvp/django-mvp-compliance/issues/225 covers bringing it up to date.

### The slug

- **A declared document's slug is fixed from the start** (006's D1 and its clarification, "Until the document's first version is published, yes"). 011 added the second rule: `Document.save()` and `DocumentQuerySet.update()` refuse a new slug with `DeclaredDocumentError` while the stored slug is declared, whether or not anything is published, and ADR 0019's decision was edited to say so.
- **The document's field list holds five fields** (006's D2, "its expected set gains `slug`"). `tests/test_models.py::TestDocument::test_document_holds_no_wording` expects `id`, `name`, `slug`, `kind` and `enforced`.
- **Five slugs are reserved, not one** (008's D3 and research, `agreed/` as the one fixed route). `Document.RESERVED_SLUGS` holds `agreed`, `agree`, `data`, `delete` and `deleted`, the fixed addresses `mvp_compliance/urls.py` lists ahead of `<slug:slug>/`, added by the agree page (FS-008), the copy (FS-012) and account deletion (FS-013). `unreserved_slug()` refuses each with the code `reserved`. A bulk `DocumentQuerySet.update(slug=...)` on an unpublished document runs neither slug validator; issue https://github.com/django-mvp/django-mvp-compliance/issues/219 covers it.

### Declared documents

- **`mvp_compliance/exceptions.py` holds nine exceptions** (011's "What already exists", "exceptions.py holds four, none for this breach"). `DeclaredDocumentError` is one of them; the others were added by later features.
- **The demo declares four documents** (011's "The demo", "the three documents"). `demo/settings.py` also declares `accessibility-statement`. `seed_demo` still sets the kind of a declared document it seeds when it differs (`demo/management/commands/seed_demo.py`).
- **The receiver's module name may change.** Issue https://github.com/django-mvp/django-mvp-compliance/issues/231 proposes renaming `mvp_compliance/management.py`, because Django uses that name for management commands.
