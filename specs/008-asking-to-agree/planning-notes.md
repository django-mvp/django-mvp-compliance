# FS-008 planning notes

Built from:

- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/009-asking-to-agree/planning-notes.md (all of it; the opening paragraph and the note on Cotton components are also carried by FS-014)
- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/014-comparing-versions/planning-notes.md (the opening line and N2, both also carried by FS-005; N1 is in FS-009 and N3 in FS-010 and FS-005)

The notes come from two old specifications: 009 (asking a signed-in person to agree to what is outstanding), whose notes were written for its prototype and plan and carry no numbers, and 014 (comparing two versions of a document), whose N2 is the number the note had there. [research.md](research.md) says what was done with each. A file a note names (`spec.md`) belonged to the old specification's own folder. The maintainer's words are kept exactly as he wrote them.

## About these notes

From 009.

Notes from the maintainer for the prototype and the plan. `spec.md` says what the feature does and
never how. This file is where how is welcome. Each note is to be answered by name when the feature
is planned.

From 014.

The maintainer's comments on reviewing the prototype, in his words, one note per paragraph.

## A row of the list

From 009.

A list row carries no status badge. If the page lists the outstanding documents, a row says what
it has to say in words or by its position, not with a badge.

## Messages about the page

From 009.

An alert goes above the page title. That covers the message shown after an acceptance could not be
recorded, and any other message about the page as a whole.

## The form

From 009.

A form never starts with a titled fieldset. The request to agree is not wrapped in a fieldset
whose legend repeats the page's title.

## A reusable piece of a template

From 009.

A reusable piece of a template is a Cotton component. If the block that shows one document with
its request to agree is used more than once, it is a component and not an include.

## How a link to a comparison reads

From 014.

**N2** — On the page asking to agree, the link to the comparison: "far too detailed. Keep stuff like
this generic. 'See what's changed' is perfectly adequate."
