# FS-006 decisions

Built from:

- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/005-announcing-a-version-published/decisions.md (the opening, D1, D3, D4 and D5; D2, a removed publisher's account, is in FS-001)
- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/005-announcing-a-version-published/spec.md (its Clarifications, session 2026-09-24: the questions on what the signal is about, whether the package sends the email, the email for the site's users, and a failing receiver; the question on a removed publisher's account is in FS-001)

Each section below keeps its own numbers. A D-number or R-number, and an FR-, SC- or US-number, belongs to the old specification 005 (announcing that a version was published, now FS-006), the only source of this file; a T-number names a task in that specification's task list. Its shares on the publisher kept on the version (research R3, decisions D2 and the clarification on a removed publisher's account) are in FS-001, and the publisher shown in the admin in FS-002. Where the text names an old specification in its "FS-0NN" form and means a subject the package has now, it carries the new number of the specification that holds that subject. An R-number heading a section of the research (R1, R2, R4) names that section of the old research. An "Article" is an article of `CONSTITUTION.md`, numbered as it was when the section was written. A file the text names beside it (`spec.md`, `tasks.md`) belonged to the old specification's own folder. Issue and pull request numbers are this repository's: #12 and #42 are the issues 005 was written for. File and line references point at the code, and at Django's source, as they stood when each section was written; what the code does now is in [decisions.md](decisions.md), "Where the code differs".

## How these decisions were taken

From 005.

Rationale too long to sit inside `spec.md`, and the record of every ambiguity resolved without
escalating it. Each entry names what was unclear, what was chosen, and why the choice is
defensible.

## The signal

From 005.

### Clarifications, session 2026-09-24

- **Q**: Is the signal about a document or a version? → **A**: A version, named `version_published`.
  The glossary says publishing happens to a version, and a document is published many times over
  its life. The maintainer's ruling at intake.
- **Q**: When a receiver fails, does the publication fail with it? → **A**: No (FR-005, FR-006).
  The version is already in force when the signal is sent. Failing the request would tell the
  publisher something went wrong with a publication that succeeded, and they might try again. The
  failure is logged for the project to deal with.

### D1 — A failing receiver never fails the publication

**Ambiguous**: Django's ordinary way of sending a signal lets a receiver's error propagate to
whoever sent it. The issue says nothing about what should happen when a project's receiver fails.

**Chosen**: every receiver runs, an error in one is logged, and the publication stands and is
reported as a success (FR-005, FR-006).

**Why defensible**: the signal is sent after the publication commits, so by the time a receiver
fails the version is already in force and nothing can take that back. Letting the error through
would show the person publishing an error page for something that succeeded, and the natural
response is to try again, which the package then refuses as already published. It would also let
one broken receiver stop every receiver connected after it. The cost is that a failure is quiet
unless the project watches its logs, which is where a project already looks for errors in its own
code.

**ADR:** docs/adr/0016-a-publication-is-announced-after-it-commits-and-no-receiver-can-undo-it.md

## The package sends nothing itself

From 005.

### Clarification, session 2026-09-24

- **Q**: Should the package send the email itself, to recipients named in a setting? → **A**: No
  (FR-007). Who is told, how and when is the host project's decision, and a project usually has its
  own way of doing this already. The package provides the announcement and a ready-made email to
  send from it. The maintainer's ruling at intake.

## The two emails

From 005.

### Clarification, session 2026-09-24

- **Q**: Does the ready-made email include one for the site's users? → **A**: Yes, as a second
  email (US-4). It links to the document's public page (FS-004) and carries the summary of what
  changed (#132), and it is HTML in the site's look, built on django-mvp's email layout. The email
  for the people running the site stays plain text.

### D3 — The admin link needs a site address from the project

**Ambiguous**: the email links to the version in the admin, but a signal is sent without a request,
so the package cannot know the site's address.

**Chosen**: the project supplies the address when it renders the email (FR-018). How it supplies it
is left to planning.

**Why defensible**: the project is the only party that knows its public address, and it is already
writing the receiver that renders the email. Guessing the address from Django's sites framework
would add a dependency many projects do not install, and it is still wrong for a site served
under more than one address.

**ADR:** none — local to the email function's signature, nothing downstream inherits it

## What the package produces about a publisher

From 005.

### D4 — Versions a person published are not part of what the package produces about them

**Ambiguous**: `records.produce()` answers "everything this package holds about a person" (FR-001 of the old specification 004,
now FS-010), and its statement of coverage says so. This feature makes the package hold one more thing
about a member of staff: the versions they published, through `publisher_subject`. This spec does
not ask for that to join the answer, and adding it moves the fixed query count FS-010 pins in its
tests from one to two.

**Chosen**: the answer does not list them, and its statement of coverage stays as it is. Issue #52
proposed adding a *Versions published* section and was closed as not planned.

**Why defensible**: the answer is about what a person agreed to. Publishers are staff acting in
their role, and which versions they published is a record of their work, not their consent. The
statement of coverage is read as a statement about consent, and on that reading it is accurate.

**ADR:** docs/adr/0017-the-answer-about-a-person-covers-their-consent.md

## Testing and documenting the announcement

From 005.

### D5 — Design review carried as watch items

**Ambiguous**: the design review returned no blocking finding. Two medium findings and one low
needed a decision on whether they change the plan.

**Chosen**: all three are edits to `tasks.md`, none to the design. Receiver-error logging is
documented rather than given a logger of the package's own (T019). Every test that asserts a
receiver did or did not run executes the commit callbacks, and each refusal test carries a control
publication (T014, T016, T017). The account-removal test records a probe showing it fails with a
guarded base manager (T004). The spec-level question about the personal-record answer stays D4.

**ADR:** none — test and documentation instructions local to this feature

## Where the code differs

Checked against the code on the branch this specification was written on.

### The signal

`Version.publish()` in `mvp_compliance/models.py` registers `version_published.send_robust` with `transaction.on_commit()` as its last step inside the transaction, as R2 and D1 describe. Publishing is still done in one place only, as the old specification assumed. Since translations were added it also publishes a pending version, and that publication is announced the same way (FS-003). Four more signals are sent on the same pattern: `version_pending`, `version_returned_to_draft`, `translation_published` and `translation_returned_to_draft` (`mvp_compliance/signals.py`, FS-003). The refusals that announce nothing have grown beyond the three the old specification names. They now also include a draft whose stored row differs from the instance, and an account that has not been saved, which `Acceptance.subject_of()` refuses with `RecordError` before anything is written.

### The two emails

D3 leaves to planning how the project supplies the site's address. It is the `site_url` argument of `render_publication_email(version, replaced, site_url)` in `mvp_compliance/emails.py`, joined to the version's admin page (`admin:mvp_compliance_version_change`). The body names the publisher through `Version.publisher_display`, which reads "Unknown publisher" when nobody was recorded and "Account removed" once the account is gone.

D3 rejects Django's sites framework for the address in the email to the people running the site, and that email still does not use it. The email to the site's users, added by the clarification on 2026-09-24, takes its links the way django-mvp's email layout does. `render_new_version_email(version, replaced, request=None)` uses the request's scheme and host when a request is given, and otherwise the domain of the current `Site`. Rendered without a request it therefore needs `django.contrib.sites` installed and `SITE_ID` set, or it raises `ImproperlyConfigured` (`docs/announcing.md`, "Where its links point"). The date the email gives for when the new version applies is the version's `published_at`.

### What the package produces about a publisher

As D4 decided, `records.produce()` in `mvp_compliance/records.py` lists nothing about the versions a person published.

### Testing and documenting the announcement

D5's documentation item is `docs/announcing.md`, "When a receiver fails", which shows how to route the `django.dispatch` logger. Every test of `tests/test_models.py::TestVersionPublished` that asserts a receiver ran, or did not, runs the commit callbacks with `django_capture_on_commit_callbacks(execute=True)`. No test in the suite sets a guarded base manager on `Version`. The warning against `Meta.base_manager_name` is the comment on `Version.publisher` in `mvp_compliance/models.py`, and the account-removal test is `tests/test_models.py::TestPublisher::test_removing_the_publishers_account_succeeds_and_keeps_only_the_subject` (FS-001).
