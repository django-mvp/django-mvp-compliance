# FS-006 research

Built from:

- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/005-announcing-a-version-published/research.md (the opening, R1, R2 and R4; R3, on removing a publisher's account, is in FS-001)

Each section below keeps its own numbers. A D-number or R-number, and an FR-, SC- or US-number, belongs to the old specification 005 (announcing that a version was published, now FS-006), the only source of this file; a T-number names a task in that specification's task list. Its shares on the publisher kept on the version (research R3, decisions D2 and the clarification on a removed publisher's account) are in FS-001, and the publisher shown in the admin in FS-002. Where the text names an old specification in its "FS-0NN" form and means a subject the package has now, it carries the new number of the specification that holds that subject. An R-number heading a section of the research (R1, R2, R4) names that section of the old research. An "Article" is an article of `CONSTITUTION.md`, numbered as it was when the section was written. A file the text names beside it (`spec.md`, `tasks.md`) belonged to the old specification's own folder. Issue and pull request numbers are this repository's: #12 and #42 are the issues 005 was written for. File and line references point at the code, and at Django's source, as they stood when each section was written; what the code does now is in [decisions.md](decisions.md), "Where the code differs".

## How this research was done

From 005.

The questions the design rests on, each answered from the code on main or from Django's own source
as the project resolves it (Django 5.2.17 in the development virtualenv), never from recollection.

## A receiver that fails

From 005.

### R1 — Does anything have to be written for a failing receiver to be logged and skipped?

**Question.** FR-005 asks that a receiver's error neither undo nor hide a publication, that it be
logged, and that later receivers still run.

**Finding.** No. `Signal.send_robust()` wraps each receiver in `try`/`except Exception`, calls
`self._log_robust_failure(receiver, err)` and carries on with the next receiver
(`django/dispatch/dispatcher.py:305-309`). `_log_robust_failure` logs at `ERROR` on the
`django.dispatch` logger with `exc_info` (`dispatcher.py:263-269`).

**Consequence.** The package sends with `send_robust` and adds no handler of its own. Tests assert
the record on the `django.dispatch` logger with `caplog`.

## Sending after the commit

From 005.

### R2 — How is "sent only after it commits, never for a rollback" guaranteed?

**Question.** FR-004 and scenario 6: the receiver must see the version already in force, and must
never run for a publication that is rolled back, including one inside a caller's transaction.

**Finding.** `transaction.on_commit()` registered inside `publish()`'s `atomic()` block. Django runs
the callback once the outermost transaction commits and discards it when the block it was registered
in, or any block around it, rolls back. Called with no transaction open, the `atomic()` in
`publish()` is the outermost block, so the callback runs as it exits.

**Consequence.** Registration goes after `save()`, the last statement in `publish()` that can raise,
so a refusal never registers it. Under pytest-django's default `db` fixture every test runs inside a
transaction that never commits, so a test either captures the callbacks with
`django_capture_on_commit_callbacks(execute=True)` or uses `transactional_db` where a real commit is
the point (scenario 6).

## The email templates

From 005.

### R4 — Will `makemessages` pick up strings in `.txt` templates without a flag?

**Question.** SC-008 needs every string in both email templates in the catalog.

**Finding.** Yes. `makemessages` defaults to `["html", "txt", "py"]` when no `--extension` is given
(`django/core/management/commands/makemessages.py:360`).

**Consequence.** The templates use the `.txt` extension and the existing catalog regeneration picks
them up unchanged.
