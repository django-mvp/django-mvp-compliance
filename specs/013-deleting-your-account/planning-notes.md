# FS-013 planning notes

Built from:

- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/013-deleting-own-account/planning-notes.md (the whole file: the opening line and N1)
- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/012-copy-of-own-data/planning-notes.md (N2, which FS-011 also carries)

N1 is the number the note had in 013 (a person deletes their account and their data), and N2 the number it had in 012 (a person downloads a copy of their data), the old specifications they come from; [research.md](research.md) says what was done with each. The maintainer's words are kept exactly as he wrote them; where the text around them named him, it says "the maintainer". Issue numbers are this repository's: #48 is the issue 013 was written for.

## About these notes

From 013.

Suggestions from the maintainer for research and planning. Each is answered by name in `research.md`.

## The declaration that serves the copy serves deletion

From 012.

### N2 — The same declaration should serve deletion later

The class is the one place an app says what it holds about a person. #48 (deleting an account and
its data) can add an `erase(user)` method to it, so research should check that nothing in this
design makes that awkward. Nothing for #48 is built here.

From 013.

### N1 — The declaration that serves the copy serves deletion

Carried over from 012's planning note N2, which the maintainer wrote for this feature:

> The class is the one place an app says what it holds about a person. #48 (deleting an account
> and its data) can add an `erase(user)` method to it, so research should check that nothing in
> this design makes that awkward.

012 is now merged, so research checks the shipped `PersonalData` class rather than its design.
The three ways a kind can say it is deleted (FR-015 to FR-017) are what the method has to express:
delete the rows `get_queryset(user)` returns, nothing to do because the rows go with the account,
or the project's own code.
