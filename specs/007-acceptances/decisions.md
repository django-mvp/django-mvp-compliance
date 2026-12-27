# FS-007 decisions

Built from:

- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/003-record-who-accepted/decisions.md (all of it: the opening, D1 to D20 and "Scope raised and left out")
- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/003-record-who-accepted/spec.md (its Clarifications, session 2026-09-21, every question and answer)
- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/007-read-only-documents/decisions.md (the opening and D4; D1, D2, D5 and D6 are in FS-001, D3 in FS-002)
- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/007-read-only-documents/spec.md (its Clarifications, session 2026-09-29: the questions on acceptances of a document later made a notice and on recording an acceptance of a notice; the other three are in FS-001)
- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/009-asking-to-agree/decisions.md (D17, the batch write, also carried by FS-008, which holds the rest)

Each section below keeps its own numbers. A D-number, and an FR-, SC- or US-number, belongs to the old specification named in its section's "From" line; a T-number names a task in that specification's task list, and a code such as DR-001 names a finding of the design review recorded in that specification. The old specifications are named by their numbers: 003 (the record of who accepted which version), all of it now FS-007; 007 (documents that are read but never agreed to), whose share here is what a notice does to acceptances and to what is outstanding, the rest being in FS-001 and FS-002; and 009 (asking a signed-in person to agree), whose share here is the batch write behind `record_many()`, the rest being in FS-008, which carries the same material. Where the text names an old specification in its "FS-0NN" form and means a subject the package has now, it carries the new number of the specification that holds that subject (old FS-003, the acceptance record, is FS-007 here; FS-001 keeps its number); where it means the old specification itself, the prefix is dropped. A path into an old specification's folder, such as `001-legal-documents-kept/research.md`, names that folder as it stood at the source commit. An "Article" is an article of `CONSTITUTION.md`. A file the text names beside it (`spec.md`, `plan.md`, `tasks.md`, `sketch.md`, `planning-notes.md`) belonged to the old specification's own folder. Issue and pull request numbers are this repository's: #20 is the issue 003 was written for, #65 the issue 007 was written for, and #21 and #22 are the issues for producing everything held about a person (FS-010) and for erasing a person's records on request, which was closed as rejected (ADR 0015). File and line references point at the code as it stood when each section was written. In 003's D17 ("`research.md` R1") and in "Where the code differs", R1 to R7 name the sections of 003's research, under the same headings in [research.md](research.md), except the quoted "R5 filters it", which is the roadmap item as in D4. Every other R-number ("R3", "R4", "R5", "R9", "R10") is an item of `docs/ROADMAP.md`.

## How these decisions were taken

From 003.

Rationale too long to sit inside `spec.md`, and the record of every ambiguity resolved without
escalating it. Each entry names what was unclear, what was chosen, and why the choice is
defensible.

*Entries D7 onwards were settled at planning, after the specification merged. Each one is an ambiguity
the specification deliberately left to the design.*

From 007.

Rationale too long to sit inside `spec.md`, and the record of every ambiguity resolved without
escalating it. Each entry names what was unclear, what was chosen, and why the choice is
defensible. The five rulings made while specifying are in `spec.md` under *Clarifications*.

## What an acceptance points at

From 003.

### Clarification, session 2026-09-21

- **Q**: Can an acceptance be recorded against a superseded version, or only against the version in
  force? → **A**: Any published version, in force or superseded (FR-003). A version can be
  published between a person reading a document and their answer arriving, and recording what they
  actually read is the honest answer. Restricting to the version in force would either lose that
  acceptance or record them as having agreed to wording they never saw. What is *outstanding* is
  still measured against the version in force (FR-012), so that person is asked again.

### D2 — An acceptance can name any published version, not only the one in force

**Ambiguous**: whether the record may point at a superseded version. The obvious reading is that
people accept what is in force, so anything else is a mistake to be refused.

**Chosen**: any published version. Drafts are refused.

**Why defensible**: the race is real rather than theoretical. A person opens the document, reads
it, and a new version is published before they submit. Refusing their acceptance either throws away
something that happened or, worse, records them against wording they never read. Recording what
they actually saw is the only answer consistent with Article XII, where the stored output is the
evidence. The safety property is preserved elsewhere: what a person has *outstanding* is measured
against the version in force, so that person is simply asked again, which is the correct outcome.

Drafts are refused because a draft has no legal standing at all and accepting one would create a
record pointing at something that can still be edited.

**ADR:** none — a stated behaviour of `record()` rather than a structural choice. It is documented in `docs/models.md` where the method is described, and pinned by the tests that accept a superseded version and refuse a draft. Nothing downstream has to know it as a rule separate from the method.

### D9 — `accepted_at` is a value the record carries, not a write behaviour

**Ambiguous**: `auto_now_add=True` is the ordinary Django idiom for "when this happened" and is
shorter than setting the field.

**Chosen**: the recording method sets `accepted_at`.

**Why defensible**: `auto_now_add` makes the field a property of the write rather than of the fact,
and it rewrites on every save — the exact behaviour Article XI forbids for a row that is finished
the moment it exists. Setting it once, where the fact is recorded, also means the one field that says
*when* can be supplied by a caller importing history it already holds, should issue #22's neighbour
ever be built.

**ADR:** none — a field's definition, visible in the model and in the migration. Nothing outside this package depends on it having been decided rather than simply being so.

## One record per person and version

From 003.

### Clarification, session 2026-09-21

- **Q**: Recording the same person's acceptance of the same version twice: a second record, or an
  error? → **A**: Neither. It succeeds and leaves one record (FR-009). A repeated submission is an
  interface accident rather than a second thing that happened, and failing would break the flow in
  R4 for a person who did nothing wrong.

### D3 — Accepting the same version twice leaves one record and does not fail

**Ambiguous**: append-only could be read as meaning every submission produces a row, which would
make a double-submitted form produce two identical records. The alternative reading, that it is an
error, would fail a person who did nothing wrong.

**Chosen**: at most one acceptance per person per version. A repeat succeeds and leaves the record
that already exists.

**Why defensible**: append-only is about facts, not about submissions. Someone clicking twice has
agreed once, so two records would misrepresent what happened as much as an overwrite would. Failing
would push the problem into the flow in R4, where a person meeting an error after agreeing has no
idea whether it worked. Concurrency matters here: two simultaneous submissions have to end at one
record, which is a constraint on the data rather than a check the calling code performs.

**ADR:** none — the same as D2. It is what `record()` does, documented where the method is, and held by a database constraint rather than by a convention anybody could depart from.

## Never changed or deleted

From 003.

### D19 — The update refusal is unconditional, which is also how the review's race closes

**Decision**: `AcceptanceQuerySet.update()` refuses every call rather than only those whose queryset
currently matches a row. The review raised the check-then-write gap as a low finding; this is the
fix, and it is a simplification rather than an addition.

**Why**: the guard read `if self.exists(): raise` and otherwise fell through to `super().update()`,
two statements with a gap between them. A record committed in that gap is one the check did not see
and the update would write to, which is a recorded acceptance changed after the fact — the single
thing this model exists to prevent.

Wrapping the pair in `transaction.atomic()` would look like a fix and would not be one: under read
committed isolation another transaction can still insert between the check and the write, so the
gap survives the transaction. Closing it properly with `select_for_update()` means taking locks on
every call to guard against a case that should not be reachable at all.

The reachable case is nil. Nothing in this package updates an acceptance: `record()` goes through
`get_or_create`, and the delete collector works through the plain base manager rather than this
queryset (D17). So the condition was never letting a legitimate call through — it was only
narrowing a refusal that has no reason to be narrow. `delete()` on this queryset was already
unconditional, so this also removes an inconsistency between two guards expressing the same rule.

**Revisit if**: something in this package ever needs to update an acceptance. It would be a change
to what an acceptance is, and this guard is the right place to stop it.

**ADR:** none — a guard tightened to match the rule it already expressed, and its sibling. The rule
itself is the constitution's, not this feature's.

## Notices and acceptances

From 007.

### Clarifications, session 2026-09-29

- **Q**: What happens to acceptances of a document that is later made a notice? → **A**: They are
  kept exactly as they are and are still produced with everything held about the person (FR-007,
  US-2 scenario 4). An acceptance is a historical fact. The document's page stops saying the reader
  agreed, because the page describes the document as it now stands (FR-006), but the record is
  unchanged.

- **Q**: Is recording an acceptance of a notice ignored or refused? → **A**: Refused (FR-004), in the
  same way recording against an unpublished version is refused. Silently doing nothing would hide a
  project's bug, and creating the record would put a false statement into the evidence.

## What is outstanding

From 003.

### Clarification, session 2026-09-21

- **Q**: Is "outstanding" measured across every document, or only the ones a site enforces?
  → **A**: Every document with a version in force (FR-012). Which documents are enforced is R5's
  decision, and the record layer must not carry an enforcement policy it does not own. R5 filters
  the answer this feature gives.

### D4 — The outstanding question is answered for every document, and R5 filters it

**Ambiguous**: whether "what does this person have outstanding" should already exclude documents a
site does not enforce. A cookie policy is normally published and never enforced, so including it
looks like a bug.

**Chosen**: this feature answers for every document with a version in force. Enforcement filtering
belongs to R5.

**Why defensible**: enforcement is a policy, and a policy baked into the record layer is a policy
that cannot be changed without touching evidence handling. The account page in R9 and the site-wide
picture in R10 both want the unfiltered answer, so filtering here would force two of the three
consumers to work around it. R5 owns the per-document enforcement decision and applies it to the
answer this feature gives.

**ADR:** docs/adr/0009-outstanding-is-answered-for-every-published-document.md — the unfiltered scope and where enforcement belongs instead, with D11.

### D11 — One expression of "outstanding", narrowed for the single-document question

**Ambiguous**: FR-011 asks about one document and FR-012 about all of them, which reads like two
methods.

**Chosen**: one queryset answering FR-012, and the single-document answer is that queryset narrowed
to one primary key.

**Why defensible**: two implementations of one rule drift, and the one that drifts is the one the
flow in R4 calls on every page request. The narrowing costs a `filter(pk=...)` and an `exists()`, both
of which the database was going to do anyway, and it means the query-count bound in SC-005 is proven
once for both answers.

**ADR:** docs/adr/0009-outstanding-is-answered-for-every-published-document.md — the other half of answering the question once rather than twice.

From 007.

### D4 — ADR 0009 is amended, not superseded

**Ambiguous**: ADR 0009's decision sentence says `outstanding_for()` returns every document with a
version in force that the person has not accepted. FR-003 leaves notices out. The design review
(DR-001) found that the ADR's reasoning, which is about keeping enforcement policy out of the
answer, still holds.

**Chosen**: amend ADR 0009 in place so its decision says a notice is never outstanding, with the
reason, and leave its reasoning unchanged. No new ADR.

**Why defensible**: a notice is not a document the site chose not to enforce. Nobody can accept one,
so leaving it out is about what the answer means, not a policy on top of it. The ADR's argument
against filtering (callers want the unfiltered answer, one rule in one place) applies unchanged to
enforcement and does not apply to a kind of document that nobody can accept.

**Revisit if**: a caller ever needs notices in the answer. None of the three the ADR names does.

**ADR:** docs/adr/0009-outstanding-is-answered-for-every-published-document.md (amended)

## When the account is removed

From 003.

### Clarifications, session 2026-09-21

- **Q**: When records survive a removed account, what identifies the person they are about?
  → **A**: The record has to answer that on its own (FR-014), and a person's surviving records have
  to be findable together, because issue #21 has to produce them and issue #22 has to erase them.
  How that is held is a design decision for the implementation rather than a decision here.

- **Q**: When a project has chosen to remove acceptances along with the account, does that removal
  need the audit trail that erasure on request carries? → **A**: No. It is a behaviour the project
  configured in advance rather than an act about one named person. The audited path, and what its
  trace may hold, is issue #22's problem.

### D1 — Acceptances survive a removed account by default, and a setting says otherwise

**Ambiguous**: an account being closed or tidied up is not an erasure request, but Django's
ordinary behaviour when an account goes is that things attached to it go with it. Two readings are
defensible. Keeping the records honours Article XI, which says an acceptance is never deleted.
Removing them honours Article XIV, because a closed account otherwise leaves personal data behind
indefinitely with nobody watching it.

**Chosen**: a setting the host project controls, defaulting to the records surviving.

**Why defensible**: The maintainer's ruling that a genuinely two-sided question becomes a setting rather than a
guess. The default is the package's own position, which is that evidence outlives convenience: a
site facing a dispute about what somebody agreed to in 2029 is not helped by a record that vanished
when an administrator tidied up an account in 2027, and losing it as a side effect of an unrelated
action is precisely the failure this package exists to prevent. A site that means the opposite sets
the option and gets it, and a site that wants one person's records gone has the deliberate path in
issue #22.

The cost is named rather than hidden: under the default, closing an account does not remove what is
held about that person here, and a project that assumed it did would be wrong. That belongs in the
documentation this feature ships, not only in a setting's docstring.

**ADR:** docs/adr/0008-an-acceptance-outlives-the-account-it-names.md — the default, the setting, and the cost of the default, together with D5, D7 and D8.

### D5 — A surviving record still has to name its person

**Ambiguous**: "the records survive" is only half a statement. A record whose account is gone and
which can no longer say who it belonged to is not evidence, and the two features that read it,
issues #21 and #22, both need to find one person's records as a set.

**Chosen**: a requirement that a surviving record continues to identify the person and continues to
be retrievable with that person's other records. How that identity is held is left to the
implementation.

**Why defensible**: this is the difference between the setting doing what it says and appearing to.
It is a property of the record rather than a design, so it belongs in the specification, while the
mechanism is exactly the kind of decision that should be made with the data model in front of you.
Article XIV bears on it directly, because whatever is held for this purpose is personal data that
outlives the account, and it has to be justified where it is defined.

**ADR:** docs/adr/0008-an-acceptance-outlives-the-account-it-names.md — not separable from the decision that a record outlives its account: a record that survives and cannot say whose it is would be evidence of nothing.

### D6 — Configured removal carries no audit trail, and erasure on request is a separate problem

**Ambiguous**: R3 asks for erasure to be auditable. The setting in D1 also removes records, so it
could be read as needing the same trace.

**Chosen**: no. The setting is a standing behaviour a project configured, not an act about a named
person.

**Why defensible**: an audit trail answers "who decided this, about whom, and when". For a
configured behaviour the answer is the same for everybody and is already recorded in the project's
own configuration history. Erasure on request is the opposite: one person asked, somebody acted,
and that is worth a trace. Designing that trace is issue #22's work, including the question of what
a record of an erasure may itself hold about the person who asked for it.

### D7 — The person is held twice: a foreign key and a copied identifier

**Ambiguous**: D5 requires a surviving record to still name its person and to still be findable with
that person's others, and leaves the mechanism open. A foreign key alone cannot do it, because under
the default in D1 the foreign key is precisely what gets cleared.

**Chosen**: a nullable foreign key to the host project's user model for the ordinary relationship,
plus a `subject` column holding that account's primary key as text, written when the record is.

**Why defensible**: the two alternatives both fail on a stated requirement. An email address or login
name reattaches a person's old records to a recreated account with the same name, which the spec's
own edge case says must not happen — and it fails by looking correct. A random per-record identifier
survives but groups nothing, so issue #21 could not produce a person's records as a set and issue #22
could not erase them. The account's primary key is stable for the life of the account, is new for a
recreated one, and is already shared by every record belonging to that person. Article XIV is
satisfied by it being the least that can be held and still answer whose record this is, and the
justification sits in the field's own `help_text`.

The cost is one denormalised column that the database will not join on. That is the point: a foreign
key is a pointer to a row that may be gone, and this column has to outlive it.

**ADR:** docs/adr/0008-an-acceptance-outlives-the-account-it-names.md — holding the person twice exists only because the record outlives the account, and read apart from that it looks like redundancy.

### D8 — A callable `on_delete`, not a signal receiver

**Ambiguous**: FR-013 asks for a setting deciding what happens to acceptances when an account is
removed, and `on_delete` is fixed when the model class is built. The obvious workaround is a
`post_delete` or `pre_delete` receiver that removes the records when the setting says so.

**Chosen**: a callable in the `on_delete` position that reads the setting when the delete runs.

**Why defensible**: `on_delete` takes any callable with the collector's signature — that is all
Django's own `CASCADE` and `SET_NULL` are — so the setting can be read at deletion time rather than
at import time, which is what makes it a setting a project can change. A signal instead would mean
two mechanisms deciding one thing, running in an order nothing guarantees, and it would be skipped by
the bulk deletion paths an administrator tidying up accounts is most likely to use. One decision,
one mechanism, on the path every delete already goes through.

**ADR:** docs/adr/0008-an-acceptance-outlives-the-account-it-names.md — the mechanism that lets a setting reach an `on_delete` argument at all.

### D17 — The stated reason for leaving `lazy_sub_objs` off the callable was wrong, and is corrected

**Decision**: `research.md` R1, `plan.md`, `tasks.md` T052 and the callable's own docstring said that
giving `keep_or_remove_acceptances` a `lazy_sub_objs` attribute would route the field update into
`AcceptanceQuerySet.update()` and turn every account removal under the default into an unhandled
refusal. It would not. All four now say what actually happens, and a test pins it.

**Why**: measured on Django 5.2.17 rather than reasoned from the deletion module. The collector
builds `sub_objs` from `Acceptance._base_manager`, and `base_manager_name` is unset, so that is a
plain manager and a plain queryset with no `update()` override to reach. Adding the attribute by hand
leaves account removal working exactly as it does without it — the record survives, its user is
cleared, nothing is raised. The refusal appears only when the attribute is present *and*
`base_manager_name` names `AcceptanceManager`, putting the guarded queryset in the collector's path.
Either alone is inert.

The original reading was right about the routing and wrong about the destination, which is an easy
mistake to make from the deletion module alone: the branch at `deletion.py:476-490` genuinely does
choose between `combined_updates.update(...)` and a raw `UpdateQuery`, but which queryset class
`combined_updates` belongs to is settled somewhere else entirely.

**What changed as a result**: the prohibition stands, because the attribute buys nothing here, but it
is no longer stated as a load-bearing safety property. `TestAccountRemoval::test_the_collector_does_
not_update_through_the_guarded_queryset` asserts both halves of the pair, and was checked against the
defect — reintroducing the attribute fails it.

**Revisit if**: `Meta.base_manager_name` is ever set on `Acceptance`. That is the change that makes
the other half matter.

**ADR:** none — a correction to this feature's own research, with nothing outside it affected.

## The optional address

From 003.

### D10 — The package reads `REMOTE_ADDR` and will not parse a forwarded header

**Ambiguous**: FR-016's additional evidence means the address a request came from, and behind a proxy
`REMOTE_ADDR` is the proxy rather than the person.

**Chosen**: read `request.META["REMOTE_ADDR"]` only. A project behind a proxy is responsible for
making that value correct.

**Why defensible**: `X-Forwarded-For` is a header, so the client can set it. A package that reads it
when present has an evidence field that the person the evidence is about can fill in, which is worse
than holding nothing. Resolving it correctly needs facts only the deployment has — how many proxies
stand in front, and which of them are trusted — so this is a case where the package genuinely cannot
know and must not guess. Making `REMOTE_ADDR` correct is ordinary Django deployment work with
well-understood middleware, and it is where the knowledge lives.

**ADR:** docs/adr/0010-the-package-reads-remote-addr-and-no-forwarded-header.md — the refusal to read a forwarded header is a security position a later contributor might otherwise reverse as a convenience.

### D18 — SC-008 needed the case a real page produces, not the one with nothing supplied

**Decision**: `TestOptionalEvidence` gains `test_a_request_under_the_defaults_still_holds_no_address`,
recording with a request in hand while the setting is off.

**Why**: the story's own defaults test records without a request, so it passes whether or not the
setting is honoured — removing the setting check from `record()` entirely left the whole suite green.
That is the wrong test to rest SC-008 on, because the case it leaves uncovered is the ordinary one: a
sign-in flow has a request to hand and the project has not asked for the address to be kept. A
regression there would collect personal data the project never asked for, silently, against
Article XIV, and nothing would have failed. It was disclosed during implementation that the test passed by
construction; what was not drawn out was which case therefore went untested.

**Revisit if**: nothing. The general rule is the one already recorded about choices: a test that
passes for a reason other than the behaviour it names is not covering that behaviour, and the fix is
to find the input that separates them.

**ADR:** none — one test added to cover a criterion already specified.

### D20 — The refusal to read a forwarded header now has a test

**Decision**: `TestOptionalEvidence::test_a_forwarded_header_is_never_read_even_when_it_disagrees`
records with `REMOTE_ADDR` and three forwarded headers all naming a different address, and asserts
the held value is the connection's.

**Why**: the review found that every request the suite built set `REMOTE_ADDR` alone, so no test
distinguished reading it from reading a header. The implementation was correct and undefended:
changing it to prefer `X-Forwarded-For` — the convenience ADR 0010 predicts a later contributor
reaching for — would have passed the whole suite. A security position with no test is a position
held by whoever edits the line next.

**Revisit if**: nothing. The test is checked against the defect, and fails when the implementation
prefers the header.

**ADR:** none — a test covering a position [ADR 0010](../../docs/adr/0010-the-package-reads-remote-addr-and-no-forwarded-header.md) already records.

## Recording several at once

From 009.

### D17 — A submission is written in one batch, through a new manager method

**Ambiguous**: FR-004 says acceptances are recorded "through the recording FS-007 provides", and
FR-023 says a submission's cost must not grow with the documents agreed to. `record()` costs three
queries a document.

**Chosen**: `AcceptanceManager.record_many()` beside `record()`, writing the batch with the
queryset's own `bulk_create` and `ignore_conflicts`.

**Why defensible**: it is the same model layer and gives a batch the guarantees FS-007 gives one
acceptance: one record per person and version, an existing record untouched, nothing recorded for a
notice or a draft. The unique constraint does the work `get_or_create` does in `record()`.

**Revisit if**: an acceptance ever needs something `bulk_create` skips, such as a `save()` hook.

**ADR:** docs/adr/0022-a-submissions-acceptances-are-written-in-one-batch.md

## Building the record

From 003.

### D12 — The exceptions landed before the recording method, not after

**Decision**: `mvp_compliance/exceptions.py`'s `RecordError` and `RecordedAcceptanceError` were
committed as T015 before `AcceptanceManager.record()` (T014), reversing the order `tasks.md` lists
them in.

**Why**: `record()`'s own acceptance criterion has it raising `RecordError` on a draft version, and
T012's test (committed earlier, as designed) already asserts `pytest.raises(RecordError)`. Written
in the order `tasks.md` lists, T014's commit would import a name `exceptions.py` does not yet
define — the module fails to import, not for the reason any test intends. Landing T015 first makes
every subsequent commit's failures, and eventual passes, about the behaviour each task claims.

**Revisit if**: a later story's task list assumes `tasks.md`'s T014/T015 order matches commit
order — it does not on this branch.

**ADR:** none — commit sequencing within one story, not a design change. Both tasks' own file scope
and acceptance criteria are exactly as `tasks.md` states.

### D13 — Six pre-existing test files were extended, and that is what the check for weakened tests flagged

**Decision**: the check that flags modifications to tests written before this branch raised six
flags — `tests/conftest.py`, `factories.py`, `test_exceptions.py`, `test_factories.py`,
`test_migrations.py` and `test_models.py`. All six are accepted.

**Why**: the repository's test layout ties one test module to one source module, so a second model
in `models.py` has nowhere to go but `tests/test_models.py`, and a second factory has nowhere to go
but `tests/factories.py`. Extending those files is the layout working as intended rather than a
sign of a test being worked around. The whole of what was removed across the six files is five
import lines and one module docstring sentence, each replaced by a wider version of itself; no
assertion was changed, weakened or deleted, and the suite grew from 65 tests to 83.
`tests/test_migrations.py` reads as the one that deserves a second look, and its diff is a docstring
and a comment — the assertion itself is untouched and now covers acceptances as well as versions.

**Revisit if**: a story ever needs to change what a pre-existing test asserts, rather than to add
beside it. That is a different act and does not belong in this entry.

**ADR:** none — a record of one triage decision on one branch, with nothing downstream inheriting it.

### D14 — The two constraint tests land red on their own commits, and the migration is what turns them green

**Decision**: `tests/test_models.py::TestRecording::test_a_second_row_is_refused_by_the_database`
(T033) and `::test_two_recordings_leave_one_record` (T034) both fail on the commit that introduces
them — not for a missing table this time, but because `one_acceptance_per_person_per_version` is on
`Acceptance.Meta` (T032) and not yet in the schema pytest-django builds the test database from. Both
turn green only once T035 generates the migration.

**Why**: `tasks.md` states T033's and T034's own "Done when" as "Passes", which their own commits do
not satisfy — but a constraint's `AddConstraint` migration is what makes SQLite enforce it, and
`Meta.constraints` alone does not (confirmed by probe: `bulk_create()`-ing a duplicate row after
T032 but before T035 raised nothing). Generating a migration per model-touching task, rather than
once at the story's model-work boundary, was rejected as the alternative: T021 already established
the pattern of landing several red, table-shaped tests across T010–T020 and turning them green
together at the one migration task, and re-deriving a fresh migration after every field or
constraint would produce several migrations this story squashes when it is finished anyway (T070) for no
benefit before then. T033 and T034 follow the same sequencing T021 set, for the same reason.

**Revisit if**: a future story's migration task is skipped or reordered on the assumption that every
task before it must independently pass — on this branch, model-shape tasks are allowed to stay red
until the migration task lands, and the checks that read a story's commits should read a red
intermediate commit as expected rather than as a weakened test, the same way it already does for
T010–T020.

**ADR:** none — commit sequencing within one story, matching D12 and the precedent T021 already set.

### D15 — SC-002's third version was added at acceptance, not left as a noted gap

**Decision**: `test_accepting_a_later_version_of_the_same_document_creates_a_second_record` now
records three successive versions and asserts the first two are untouched, rather than two versions
with only the first checked.

**Why**: SC-002 states the outcome in terms of three successive versions and the first two being
exactly what they were when written. The shortfall was raised as a concern during implementation, with
the argument that the mechanism — per-row uniqueness plus `Meta.ordering` — has no version-count-dependent
behaviour, which is true and is why nothing was broken. It is still the wrong test to leave behind:
a criterion that names a cardinality should be read back by a test that reproduces it, so the test
fails if anyone later introduces a behaviour that only shows up past the second record. The cost was
six lines.

**Revisit if**: never as stated — but the general rule is worth keeping, that a success criterion
naming a specific count is reproduced at that count rather than at the smallest count that exercises
the same branch.

**ADR:** none — a test brought up to the criterion it already cited.

### D16 — Main was integrated mid-feature, because the pull request was running no checks at all

**Decision**: `origin/main` was merged into this branch after US-3 rather than when the feature was finished, and
the conflicts were resolved as described below.

**Why**: the authoring and publishing feature merged to main while this branch was being built, and
the two branches touched the same five files. A conflicted pull request has no merge commit for
GitHub to build, so no `pull_request` workflow runs at all — the branch was not failing its checks,
it had stopped having any. Every green check on the pull request predated the whole of this feature's
code. Waiting until the feature was finished would have meant three more stories with no continuous integration
and a larger conflict to resolve at the point where the margin for error is smallest.

**What the resolution decided**:

- **Both branches added a `UserFactory`.** Main's is kept and this branch's is dropped. Main's
  carries an email, staff and superuser flags and a usable password, which the admin tests need and
  which nothing here is harmed by. Two factories for one model is what the testing standard exists
  to prevent. This branch's `test_two_builds_do_not_collide` is therefore gone, replaced by main's
  `test_two_builds_do_not_collide_on_username`, which asserts the same thing under the name the
  sibling factories already use. The evidence recorded for T001 names the old test, which
  no longer exists.
- **Both branches took migration `0002`.** This branch's two migrations are renumbered to `0003` and
  `0004` and now depend on main's `0002_version_publish_permission`, because two leaf nodes on one
  app is a state Django refuses to migrate at all. T070's squash target moves to `0003_*`
  accordingly.
- **The catalogue had to be regenerated now rather than at T071.** Main added a test that every
  translatable string this package ships appears in the shipped catalogue, and this feature's
  strings did not. Regenerating it turned up exactly the failure the catalogue's own header warns
  about: the entry for "An acceptance cannot be deleted." was marked fuzzy and given "A published
  version cannot be deleted." as its text. It is corrected.
- **The README's claim that the package registers nothing in the admin is deleted**, because main
  made it false.

**Revisit if**: nothing here. The general point worth keeping is that a conflicted pull request
reads as quiet rather than broken, so "no failing checks" and "checks passing" have to be told apart
by looking.

**ADR:** none — a record of one integration on one branch.

## Scope raised and left out

From 003.

**Bringing in acceptances from a previous system.** A site adopting this package usually has
acceptance history already, most often from `django-termsandconditions`. Those are facts that
happened, and appending them breaks no rule here. It is covered by no roadmap item, and it was
raised at intake as a possible gap rather than folded into this feature, because importing records
whose original wording may not be available raises questions this specification does not answer.

**ADR:** none — a scope boundary rather than a design decision. It records what this feature does not do and points at the issue that would do it, which is what an issue is for.

## Where the code differs

Checked against the code at the source commit. Each item names the material above that no longer matches, what the code does instead, and why where history shows it.

### Recording an acceptance

- **A notice is refused on every creating route, `bulk_create()` included** (007's "Every route that creates an acceptance", which names `bulk_create()` as the one route a check in `save()` does not cover). `AcceptanceQuerySet.bulk_create()` (`mvp_compliance/models.py`) calls `Acceptance.refuse_if_notice()` once for the whole batch and writes none of it when any version belongs to a notice, except on a migration's historical model, whose schema may predate the kind. `Acceptance.save()` calls it for a new row, and `AcceptanceManager.record()` calls it before `get_or_create()`, as the research proposed. `refuse_if_notice()` reads the kind from the database, so a document instance loaded before the document became a notice lets nothing through. `record_many()` goes through the same `bulk_create()`.
- **The refusal of a draft is in the two recording methods only** (003's D2, "Drafts are refused"; R3, which builds the uniqueness on `get_or_create()` inside `record()`). `record()` and `record_many()` refuse a version whose `is_published` is false. `Acceptance.objects.create()`, saving a new `Acceptance(...)` and `bulk_create()` do not, and nor do they check that `subject` agrees with `user`. Issue https://github.com/django-mvp/django-mvp-compliance/issues/202 covers both.

### Never changed or deleted

- **`update()` is refused whatever it matches** (003's R2 table, "Refuse whenever the queryset matches anything"). `AcceptanceQuerySet.update()` raises `RecordedAcceptanceError` on every call, for the reason 003's D19 gives, and `tests/test_models.py::TestAcceptanceImmutability::test_an_update_matching_nothing_is_refused_too` holds it.
- **There is no erasure route, and none will be built** (003's R2, "Erasure on request (issue #22) will need a deliberate, audited route of its own"; R7, "The one path that should remove records is issue #22"; D1, "the deliberate path in issue #22"; D5, D6, D7 and D9 on issues #21 and #22; the clarifications on surviving records and on configured removal). Issue #22 was closed as not planned. ADR 0015 decides that no path in the package deletes, blanks or selects among a person's acceptances because that person asked; the one route that removes acceptances is removing the account with `MVP_COMPLIANCE_ACCEPTANCES_SURVIVE_ACCOUNT_REMOVAL = False` (`keep_or_remove_acceptances`). The page where a person deletes their own account leaves acceptances to that setting (FS-013). Issue https://github.com/django-mvp/django-mvp-compliance/issues/225 reported the old specification text that still described the route.

### What is outstanding

- **A notice is never outstanding** (003's R4 query and D4, D11 and the clarification on enforced documents, "every document with a version in force"). `DocumentQuerySet.outstanding_for()` adds `.exclude(kind=Document.Kind.NOTICE)` to the query R4 sets out, still one statement with a subquery, and `Document.is_outstanding_for()` is still that queryset narrowed to one primary key. ADR 0009 was amended in place, as 007's D4 records.
- **The enforcement filter exists, on top of the unfiltered answer** (003's D4, "R5 filters it"; 007's "Every route that answers 'still has to accept'", which finds two routes). `DocumentQuerySet.enforced_outstanding_for()` narrows `outstanding_for()` to documents whose `enforced` is on, and `DocumentManager` forwards all three. The site-wide check (`mvp_compliance/middleware.py`) asks `enforced_outstanding_for()`, and the page that asks (`AgreementView`, `mvp_compliance/views.py`) asks `outstanding_for()`. Both are FS-008. Every route is still built on the one expression.
- **Asking about an account with no primary key raises** (003's R4, which assumes a person). `outstanding_for()` derives the subject with `Acceptance.subject_of()`, which raises `RecordError` for an anonymous visitor. Issue https://github.com/django-mvp/django-mvp-compliance/issues/204 covers it.

### When the account is removed

- **A recreated account inherits nothing only while primary keys are never handed out again** (003's R5, "a recreated account gets a new one"; D7). A user model with a natural primary key, or a sequence reset after a restore, gives a new account an old account's key, and with it the old acceptances. Issue https://github.com/django-mvp/django-mvp-compliance/issues/203 covers it.
- **The project, not the package, links a surviving record to a person** (003's R5 and D5 and D7, which leave issue #21 to find a person's records as a set). `Acceptance.objects.for_subject()` finds them by the stored identifier, and `records.produce()` (FS-010) reads it. ADR 0014 decides that the package holds nothing else identifying about a removed account, and `docs/models.md` ("Keeping surviving records findable") shows the table and `pre_delete` receiver a project writes. Issue https://github.com/django-mvp/django-mvp-compliance/issues/231 proposes guarding that receiver with `acceptances_survive_account_removal()`.
- **The migrations were replaced by one initial migration** (003's D16, "This branch's two migrations are renumbered to `0003` and `0004`"; "T070's squash target moves to `0003_*`"). Pull request https://github.com/django-mvp/django-mvp-compliance/pull/84 replaced the pre-release migrations with `mvp_compliance/migrations/0001_initial.py`, which creates `Acceptance` and `one_acceptance_per_person_per_version`. Today's `0003_version_summary.py` and `0004_pending_and_translation.py` are about versions.

### The optional address

- **The one optional piece of evidence is the address** (003's R6, "FR-016 lets a project hold more than the three facts"). `Acceptance.ip_address` is the only one, filled from `AcceptanceManager.connecting_address()` when `MVP_COMPLIANCE_RECORD_IP_ADDRESS` is on, for `record()` and `record_many()` alike. The value is stored without checking that it is an address; issue https://github.com/django-mvp/django-mvp-compliance/issues/204 reports that a scoped IPv6 address or an empty string fails the insert on PostgreSQL.

### Recording several at once

- **`bulk_create()` opens its own transaction** (009's "One submission stored together or not at all", in FS-008, which says the view's `transaction.atomic()` keeps a submission whole). Django's `QuerySet.bulk_create()` writes inside `transaction.atomic(savepoint=False)`, so `record_many()` writes its batch whole or not at all on its own. `AgreementView.record_agreed()` calls it (FS-008).
- **On MySQL and MariaDB the batch write can drop a row silently** (009's research, which names SQLite, PostgreSQL and Oracle). `ignore_conflicts=True` becomes `INSERT IGNORE` there, which turns more than duplicate rows into warnings. Issue https://github.com/django-mvp/django-mvp-compliance/issues/204 covers it.
