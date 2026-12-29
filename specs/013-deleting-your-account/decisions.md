# FS-013 decisions

Built from:

- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/013-deleting-own-account/decisions.md (the whole file, D1 to D12)
- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/013-deleting-own-account/spec.md (its Clarifications, session 2026-10-23, every question and answer)

Each section below keeps its own numbers. A D-number, an N-number, and an FR-, SC- or US-number, belongs to the old specification named in its section's "From" line: 013 (a person deletes their account and their data), now FS-013; and 012 (a person downloads a copy of their data), now FS-011 for declaring what the project holds about a person and FS-012 for the page and the copy. An N-number names one of the maintainer's planning notes for that specification, kept in [planning-notes.md](planning-notes.md). A T-number names a task in that specification's task list, and an identifier such as SPC-001, ARC-003 or SEC-004 a finding of its design review. Where the text names an old specification in its "FS-0NN" form and means a subject the package has now, it carries the new number of the specification that holds that subject; where it means the old specification itself, the prefix is dropped. An R-number ("R11") is an item of `docs/ROADMAP.md`. An "Article" is an article of `CONSTITUTION.md`. A file the text names beside it (`spec.md`, `plan.md`, `tasks.md`, `sketch.md`) belonged to the old specification's own folder; the sketch is the working mock-up of the pages that was approved before anything was planned. Issue numbers are this repository's: #48 is the issue 013 was written for, #47 the issue 012 was written for, and #116 the open issue on preparing a copy in the background. File and line references point at the code as it stood when each section was written; what the code does now is in "Where the code differs" at the end of this file.

## Who removes the account

From 013.

### Clarification, session 2026-10-23

- **Q**: Who removes the account itself, the package or the project's code? → **A**: The package,
  after every declared kind's deletion has run (FR-009). Leaving it to each project's code would
  let a page that says the account is deleted sit on a site where it is not. Agreed with the maintainer before
  the spec. Article XIII says the package never deletes data held in another application's models,
  and the account belongs to the project's user model, so the build amends that article to name
  this one removal, and a new ADR records it.

### D1 — The package removes the account, which Article XIII does not yet allow

Article XIII says code in this package never deletes data held in another application's models.
The account is a row of the project's user model, so removing it is exactly that. The alternative
was to leave removing the account to the project's own code and check afterwards that it is gone.
It was put to the maintainer with the reading of the issue, and he chose the package removing it: a page that
says an account has been deleted must not depend on each project remembering the last step.

The build amends Article XIII to name this one removal: the signed-in person's own account, at their
request, after every kind the project declares has run its own deletion. Everything else the
project holds is still reached only through the project's code. A new ADR records the amendment and
the reason.

**ADR:** docs/adr/0029-the-package-removes-the-persons-own-account.md

### D8 — `erasure = DELETE` is the project's hook, read the same way as the copy

The design review found that FR-015 has package code delete project rows, which the amendment in D1
did not name. FS-012 already reads project rows in package code, through the kind's own
`get_queryset(user)`, under Article XIII's "reached through a documented hook the project
implements". `erasure = DELETE` deletes exactly those rows through the same hook, so the amendment
names it beside the account: the package deletes the person's own account, and the rows a declared
kind's own `get_queryset(user)` names when that kind asks for it. Nothing else the project holds is
touched except by the project's `erase`. FR-015 was in the approved spec, so this keeps the spec
and states the rule it already implied.

**ADR:** docs/adr/0029-the-package-removes-the-persons-own-account.md

## How a kind says how it is deleted

From 013.

### Clarification, session 2026-10-23

- **Q**: How does a project say what deleting a person means for its data? → **A**: Through the
  kinds it already declares for the copy (FS-011), each saying how its records are deleted
  (FR-014 to FR-017). One declaration then covers what a person can see about themselves and what
  they can delete, and the page's list of what will be deleted is the same list the deletion
  runs. A separate hook would let the two drift apart.

### D4 — A kind says how it is deleted with `erasure` or its own `erase()`

`erasure = PersonalData.DELETE` deletes what `get_queryset(user)` returns, `erasure =
PersonalData.WITH_ACCOUNT` leaves the rows to the account's own removal, and overriding
`erase(user)` runs the project's code. A single attribute would need a third value meaning "I wrote
my own", which is the override written twice. A single method with nothing ready-made would make
every project write `get_queryset(user).delete()` by hand for the common case (SC-001).

**ADR:** docs/adr/0029-the-package-removes-the-persons-own-account.md

## When deletion is offered

From 013.

### Clarification, session 2026-10-23

- **Q**: Does adding deletion break a project that declared its kinds for the copy alone? →
  **A**: No (FR-018). A project whose kinds say nothing about deletion gets no page and no error.
  Saying how one kind is deleted is the project starting to offer deletion, so from then on a kind
  that says nothing is an error at start-up (FR-019): a deletion that skipped a kind would tell the
  person something untrue.

### D2 — Deletion is switched on by the declarations, not by a setting of its own

A separate setting would let a site offer deletion while some declared kind had never said how it is
deleted, so the page would promise more than the deletion does. Tying the page to every declared
kind saying how it is deleted (FR-018, FR-019) makes the declarations the only switch, and leaves a
project that declared its kinds for the copy alone exactly as it was.

**ADR:** docs/adr/0029-the-package-removes-the-persons-own-account.md

## The deletion is immediate

From 013.

### Clarification, session 2026-10-23

- **Q**: Is the deletion immediate? → **A**: Yes. No waiting period, no undo, no staff approval.
  Agreed with the maintainer before the spec. A site that wants a period of grace builds it on the notice
  (US-3).

## The person's acceptances

From 013.

### Clarification, session 2026-10-23

- **Q**: What happens to the person's acceptances? → **A**: Whatever the existing account-removal
  setting says (FR-013, ADR 0008), kept by default. This feature adds no route that removes one
  (ADR 0015).

## Files outside the database

From 013.

### D3 — Files outside the database are the kind's own responsibility

FR-011 promises that nothing in the database changes when a deletion fails. A file a kind's own code
has already removed from storage cannot be put back by rolling the database back. Research decides
whether the package can do better than documenting this, for instance by running the kinds that
only delete rows first. The spec promises no more than the database.

**ADR:** none — superseded by D5, which ADR 0029 records

### D5 — Files go in `on_commit`, from the kind's own code

D3 asked whether the package can do better than documenting that files are not rolled back. It can
show the way without touching storage itself: a kind that removes files does it in
`transaction.on_commit()` from its `erase`, so they go only when the deletion has committed. The
demo's `Uploads` kind does this and the how-to documents it. The package never deletes a file.

**ADR:** docs/adr/0029-the-package-removes-the-persons-own-account.md

### D10 — The failure alert keeps its approved wording

"Nothing was removed" holds for the database by FR-011, and for files when a kind removes them in
`on_commit` (D5), which the how-to documents. A kind that removes files outside that pattern is the
limit D3 already names.

**ADR:** none — the wording of one alert, local to this feature

## Confirming the deletion

From 013.

### D6 — The person types their email address

Asked for by the maintainer at the sketch, in place of the checkbox. The email address over a fixed word: it
needs no translation and names the account being deleted. An account with no email address types
its username. Compared ignoring case and surrounding spaces.

**ADR:** none — a choice of screen made by eye at the sketch, recorded in sketch.md

## Where the deletion lives

From 013.

### D7 — Deletion is a function, the view calls it

`delete_account(user, kinds)` in `mvp_compliance/deletion.py` holds the transaction, so the view's
post is about the request and a project's own management code could run the same deletion. It is
the only new module.

**ADR:** none — where one function lives, local to this feature

## Design review and building

From 013.

### D9 — SC-003 names the routes that act on an account

The page shown after a deletion must answer somebody not signed in, which SC-003 as first written
forbade. It now reads "every route the feature adds that acts on an account". The two routes it
covers are unchanged.

**ADR:** none — a wording correction to the specification

### D11 — Design review applied

SPC-001 (every failure becomes `AccountDeletionError`, including `user.delete()` and commit),
SPC-002 (D8), ARC-003 (the signal in `on_commit`), SEC-004 (`csrf_protect`), SPC-005 (scenario 5's
other halves tested), SPC-006 (reserved slugs), ARC-007 (`kind_path`), ARC-008 (a broken kind
module never breaks the URLconf), SPC-009 (D10), SPC-010 (D9). Remedies checked against each
finding's evidence in plan.md and tasks.md.

**ADR:** none — a record of review findings applied, nothing downstream inherits it

### D12 — US-3 built without handing it on

One signal and its send, three tests, following the shape `personal_data_copied` already has. Handing it
on would have cost more than the work. Its tests were written first and seen to fail, and the
send was checked to be on commit by moving it out of `on_commit` and watching the first test fail.

**ADR:** none — how this story was built, nothing downstream inherits it

## Where the code differs

Checked against the code on the worktree. Each entry names the carried text and says what the code does instead.

### When deletion is offered

- **E009 also catches an `erasure` that is neither constant** (013's research, "When the page exists": "`mvp_compliance.E009`, one per kind that says nothing, raised only when at least one other kind does say how"). `check_erasure()` in `mvp_compliance/checks.py` reports both, one error per kind, and nothing while no kind says anything (`tests/test_checks.py::TestErasureCheck`).
- **The menu entry carries its own condition** (013's research, "When the page exists": "the entry follows the route with no code of its own"). The "Delete account" entry in `mvp_compliance/menus.py` is offered under `check=lambda request, **kwargs: deletion_offered()`, so the menu never tries to reach the page while deletion is not offered and logs nothing about it. It sits under the account area's "Privacy" heading (FS-009).
- **`deletion_offered()` swallows any failure** (013's D11, ARC-008: "a broken kind module never breaks the URLconf"). It is so, and a kind that fails to import then removes the page quietly while the copy page fails: issue https://github.com/django-mvp/django-mvp-compliance/issues/230. A `WITH_ACCOUNT` kind whose rows do not in fact go with the account, and `erasure = DELETE` on a kind with no `get_queryset`, pass the check: issue https://github.com/django-mvp/django-mvp-compliance/issues/214.
- **`deleted/` is mounted with the delete page** (013's research, "When the page exists"). It is routed in `mvp_compliance/urls.py` under the same `deletion_offered()` condition as `delete/`, ahead of the slug route, and the slugs `delete` and `deleted` are reserved (FS-001), so a site that offers no deletion has no page that says an account was deleted: issue https://github.com/django-mvp/django-mvp-compliance/issues/218.

### The deletion

- **A failure after the commit** (not in the old text beyond 013's D11, SPC-001). `delete_account()` in `mvp_compliance/deletion.py` raises `AccountDeletionError` only while the account still exists; a step a kind registered with `transaction.on_commit` that fails once the deletion has committed is logged, and the deletion stands (`tests/test_deletion.py::TestDeleteAccountAfterCommit`). Whether the account still exists is asked of the default manager, which a filtering manager can answer wrongly; under `ATOMIC_REQUESTS` the deletion is only a savepoint; and two submissions at once each run every `erase`: issue https://github.com/django-mvp/django-mvp-compliance/issues/216.
- **When `account_deleted` is sent** (013's research, "Telling the project": "sent with `send_robust` after the atomic block has committed"). `DeleteAccountView.post()` registers `announce()` with `transaction.on_commit` after `delete_account()` returns and the browser is signed out (013's D11, ARC-003), so an outer transaction that rolls back sends nothing.

### The page

- **The confirmation field's button** (013's research, "Confirming identity, and confirming the deletion", describes the typed address). `mvp_compliance/static/mvp_compliance/delete_account.js` also keeps the delete button disabled until the field matches the address the form carries in `data-expected`; the server refuses a mismatch whatever the button does.
- **`csrf_protect` on the view** (013's D11, SEC-004). `DeleteAccountView` carries it beside `reauthentication_required` on `get` and `post`, so a submission replayed by allauth's confirmation page is still checked.
- **The link to the copy when the copy page is not mounted** (013's research, "What the page shows": "The template still checks"). It does: `copy_url` is `None` and the page states only that deleting cannot be undone. No test covers it: issue https://github.com/django-mvp/django-mvp-compliance/issues/234.
- **What is kept, and ADR 0015** (013's clarification on acceptances, and FR-013). The "What is kept" card says a kept acceptance "no longer names your account", while it keeps the removed account's key and, when recorded, the address; the page lead says it removes "what this site holds about you"; and with `MVP_COMPLIANCE_ACCEPTANCES_SURVIVE_ACCOUNT_REMOVAL = False` the page removes acceptances at the person's request, which ADR 0015's first sentence says never happens: issue https://github.com/django-mvp/django-mvp-compliance/issues/215. The failure alert's "Try again later" and its split translation strings: issues https://github.com/django-mvp/django-mvp-compliance/issues/213 and https://github.com/django-mvp/django-mvp-compliance/issues/218.

### Confirming who the person is

- **ADR 0028 and E008 speak only of the copy** (013's research: guarded "exactly as `PersonalDataView` is (ADR 0028)"). The delete page relies on the same confirmation, but the ADR and the check's message name only the copy: issue https://github.com/django-mvp/django-mvp-compliance/issues/225.
- **A person stopped by the agreement check** cannot reach allauth's confirmation page, so cannot delete their account without agreeing first: issue https://github.com/django-mvp/django-mvp-compliance/issues/197.
