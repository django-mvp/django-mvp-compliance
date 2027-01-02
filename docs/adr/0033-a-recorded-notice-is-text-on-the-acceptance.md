# ADR 0033 — A recorded notice is text on the acceptance

**Status:** accepted

## Decision

An acceptance given on a page that showed translated text keeps two plain columns: `language`, the
code of the language shown, and `translation_notice`, the full words of the notice the person was
shown, telling them the text was a translation and the original governs. Both are empty for an
acceptance given on the original, and the database holds them together: both empty or both filled.
They are written once, when the acceptance is made, and are refused every change and delete by the
guards that already refuse them for the rest of the row.

The words are built once by `TranslationNotice`, so the text a page prints and the text an
acceptance keeps come from one place. What is kept is the text, never a key into a translation
catalogue or the name of a template.

No column names a translation. The wording a person was shown is found later from the language and
the moment of the acceptance: of the wordings that had been put live for that version and language,
the one with the latest `published_at` at or before `accepted_at`. Every wording is kept with the
time it went live (ADR 0032), so the answer is exact.

## Why

A language alone says nothing about whether a person was told the original governs. The notice comes
from a translation catalogue, which can be reworded after the fact, so a key or a template name would
read differently in a year from what the person read. Keeping the words is the only way the record
stays evidence.

A foreign key to the translation would be a second source for a fact the history already holds
exactly, and would need a guard of its own. Reading the history keeps the acceptance at five plain
fields and one constraint.

## Revisit if

An acceptance has to point at the wording it was given on directly, for example because wordings stop
being kept with the time they went live, or because a site needs to query acceptances by the wording
they were given on.
