# FS-008 decisions

Built from:

- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/009-asking-to-agree/decisions.md (all of it: the opening and D1 to D24; D17 is also carried by FS-007)
- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/009-asking-to-agree/sketch.md (one sentence of "What the screens need from the code", on the order of the rows, quoted in "Where the code differs"; the rest of the file is not carried)
- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/009-asking-to-agree/spec.md (its Clarifications: sessions 2026-10-12 and 2026-10-26, every question and answer)
- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/010-site-wide-agreement-check/decisions.md (all of it: the opening, "The reading of issue #87 this specification is written to" and D1 to D22)
- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/010-site-wide-agreement-check/spec.md (its Clarifications: session 2026-10-12 and session 2026-10-12 in review, every question and answer)
- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/014-comparing-versions/decisions.md (D6, which FS-009 also carries; D2, D7, D10 and D12, which FS-005 carries too, D7, D10 and D12 also in FS-009 and D7 also in FS-010)
- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/014-comparing-versions/spec.md (its Clarifications: session 2026-10-26, "When a person accepted several versions of a document, which one is compared with the version in force?", which FS-009 also carries; session 2026-10-27, "How detailed is the wording of a link to a comparison?", which FS-005 and FS-009 also carry)

Each section below keeps its own numbers. A D-number, and an FR-, SC- or US-number, belongs to the old specification named in its section's "From" line; a T-number names a task in that specification's task list, and N2 names one of the maintainer's notes on 014's prototype, kept in [planning-notes.md](planning-notes.md). The old specifications are named by their numbers: 009 (asking a signed-in person to agree to what is outstanding) and 010 (applying the agreement check across the whole site), all of both now FS-008, apart from replacing the page's template, which is FS-014; and 014 (comparing two versions of a document), whose share here is the comparison offered on the page that asks, the rest being in FS-005, FS-009 and FS-010. 010 amended three of 009's requirements (FR-008, FR-012 and FR-018) on when the page lets a person go; the specification states the rule as it now stands, and 009's text below keeps the rule it was written to. Where the text names an old specification in its "FS-0NN" form and means a subject the package has now, it carries the new number of the specification that holds that subject (old FS-003, the acceptance record, is FS-007 here, and old FS-008, the account area's list, is FS-009); where it means the old specification itself, the prefix is dropped, so "009" and "010" are the two old specifications this one is built from. The other old specifications named that way are 002 (writing and publishing in the admin, now FS-002), 004 (producing everything held about a person, now FS-010), 006 (the document pages, now FS-004) and 008 (the account area's list of what a person agreed to, now FS-009). An "Article" is an article of `CONSTITUTION.md`. A file the text names beside it (`spec.md`, `plan.md`, `tasks.md`, `sketch.md`, `planning-notes.md`) belonged to the old specification's own folder, except that the planning notes of 009 and 014 that bear on this page are kept in [planning-notes.md](planning-notes.md). Issue and pull request numbers are this repository's: #86 is the issue 009 was written for, #87 the issue 010 was written for, #132 the issue for the summary of what changed and #133 the issue 014 was written for. Every R-number ("R4", "R5", "R6", "R10") is an item of `docs/ROADMAP.md`. File and line references point at the code as it stood when each section was written.

## How these decisions were taken

From 009.

Rationale too long to sit inside `spec.md`, and the record of every ambiguity resolved without
escalating it. The feature request (#86) was read and specified without a round of questions, so
each place it was silent was filled with a reading and is listed here. Each entry names what was
unclear, what was chosen, and why the choice is defensible. Any of them can be overruled in review
of the specification.

From 010.

Rationale too long to sit inside `spec.md`, and the record of every ambiguity resolved without
escalating it. Each entry names what was unclear, what was chosen, and why the choice is
defensible. This specification was written without a round of questions to the maintainer, so
every reading of issue #87 that the issue did not state outright is recorded here, where it can be
overruled.

## A page that asks, and a check that sends people to it

From 009.

### D1 — The request is read as one page, and the page stops nobody

**Ambiguous**: the request says a person "should be shown that version in full and asked to
agree", and also that deciding when a person is sent there is separate work. It does not say
whether the page itself holds a person until they agree.

**Chosen**: the feature is a page a person is sent to or opens. It records and returns. It can be
left like any other page, and leaving records nothing (FR-024). Holding a person until they agree
is enforcement, which is R5 (#87).

**Why defensible**: #87 owns the site-wide check, the addresses that stay reachable and whether a
document is enforced at all. A page that trapped a person would decide enforcement here, for every
document, before that feature has said which documents are enforced.

**Revisit if**: R5 needs the page to behave differently for an enforced document than for one left
to the person's own time.

**ADR:** none — a scope ruling between this feature and the site-wide check; nothing else inherits it

From 010.

### The reading of issue #87 this specification is written to

A developer adds one middleware and the whole site is checked. A signed-in user who has not
accepted the current version of an enforced document is sent to the page from issue #86, with the
address they wanted. The page that asks, the package's other addresses, signing out and static and
media files stay reachable with no configuration, and a project lists more. Accounts are let past
by name in the settings or by a permission the package provides. Whoever manages the documents
sets enforcement per document in the admin. A user with nothing stopping them costs no database
query on ordinary requests, at the price of a short, configurable delay before a change reaches
them. It serves G3. The page itself, the kind of a document and the answer to what is outstanding
belong to #86, FS-001 and FS-007 and are not respecified.

### D1 — The check is switched on with a middleware, and is off without it

**Ambiguous**: the issue says "switch the check on for the whole site in one place" and does not
say where.

**Chosen**: one middleware added to the project's `MIDDLEWARE`. No separate on/off setting.

**Why defensible**: it is where an experienced Django developer looks for behaviour that applies
to every request, and Django's own `LoginRequiredMiddleware` set the pattern. A second setting
beside it would be two switches for one thing. Being off by default means an upgrade changes
nothing (FR-002).

**ADR:** docs/adr/0024-the-site-wide-check-is-a-middleware-and-is-off-until-a-project-lists-it.md

### D10 — Visitors who are not signed in are never checked

**Ambiguous**: whether the check also demands a sign-in.

**Chosen**: no. A visitor who is not signed in passes untouched.

**Why defensible**: an acceptance names a user (glossary), so there is nobody to ask. Requiring a
sign-in is a separate decision the project already makes with Django's own tools.

**ADR:** docs/adr/0024-the-site-wide-check-is-a-middleware-and-is-off-until-a-project-lists-it.md

## What the page lists, and how a person answers

From 009.

### Clarifications, session 2026-10-12

- **Q**: When several documents are outstanding, does a person agree to them with one answer, or
  to each one separately? → **A**: Separately, in one submission (FR-003). An acceptance is the
  record that a person agreed to one version of one document, and an answer that covers three
  documents at once is weaker evidence for each of them. One submission still keeps it to a single
  sitting.
- **Q**: Does the page carry each document's wording, or link to it? → **A**: It links (FR-002).
  Review of the prototype found the wording of several documents too much for one page. Each
  version already has a page of its own, and the link leads to the exact version the acceptance
  will name. Whether the link was opened is not tracked (FR-005).

### D2 — The page asks about everything outstanding, not only what is enforced

**Ambiguous**: #87 will let a compliance editor decide, per document, whether an outstanding
acceptance stops a person. The request does not say whether the page lists only documents that
stop a person.

**Chosen**: every document outstanding for the person is on the page, as FS-007 answers the
question today (FR-001). The person is sent on when nothing is outstanding (FR-008).

**Why defensible**: enforcement per document does not exist yet, and FS-007 deliberately answers
for every published document people agree to (ADR 0009). A document left for a person to accept in
their own time still needs somewhere to be accepted, and this is the only such place.

**Revisit if**: R5 is specified. It may narrow what a person must clear before being sent on to
the enforced documents, with the rest offered and not required. That would change FR-008 and
FR-012 and should be made there as an amendment to this spec.

**ADR:** none — holds only until the site-wide check decides which documents are enforced

### D3 — Each document is agreed to separately, in one submission

**Ambiguous**: "they deal with all of them in one sitting" could mean one answer for everything, or
one answer per document given together.

**Chosen**: one answer per document, one submission (FR-003).

**Why defensible**: an acceptance is the record that a person agreed to one version of one
document. A single answer covering several documents is weaker evidence for each. One submission
still meets "one sitting instead of being sent round once per document".

**Revisit if**: the prototype shows that separate answers make the page harder to complete than a
person will tolerate.

**ADR:** none — a choice about one form; the specification carries it as FR-003

### D14 — The page lists the documents and links to their wording

**Ambiguous**: the request says a person "should be shown that version in full". The first
prototype put each document's wording on the page, in a scrolling region when several were
outstanding.

**Chosen**: the maintainer ruled, on the prototype, that the page does not show documents in full.
Each outstanding document is one entry: its name, its version, a link to that version's own page
and the request to agree. FR-002, FR-005, SC-003 and the scenarios that spoke of wording on the
page were rewritten to say so.

**Why defensible**: it is the maintainer's ruling on the screen he was asked to judge. Every
published version already has a page that serves its stored wording, so nothing has to be
rendered twice, and the link names the exact version the acceptance will point at. The record
still says which version a person agreed to. It does not say they read it, and it never did: a
scrolling region proved no more.

**Revisit if**: a project needs evidence that the wording was opened before the agreement was
given. That would be new tracking and new personal data, and would need its own decision.

**ADR:** none — a ruling on one screen; the specification carries it as FR-002

### D10 — Not agreeing leaves no record

**Ambiguous**: the roadmap says "what they do next is recorded", which could include a refusal.

**Chosen**: only an acceptance is recorded. A person who does not agree leaves no record (FR-024).

**Why defensible**: CONTEXT.md defines an acceptance as a historical fact, and the package has no
record of a refusal. The request itself speaks only of recording the acceptance. A refusal record
would be new personal data about a person who did nothing, which Article XIV would need declared.

**Revisit if**: R10 needs to tell "was asked and did not agree" from "was never asked".

**ADR:** none — records nothing new; the glossary already says an acceptance is the only record

## Required and optional, and when the page lets a person go

From 009.

### Clarification, session 2026-10-12

- **Q**: What happens when a person agrees to some of the documents shown and not the rest? →
  **A**: What they agreed to is recorded, and the page comes back with what remains (FR-012).
  Discarding an agreement a person gave because they withheld another would leave the record
  saying less than what happened.

### D4 — Agreeing to part of what is shown is recorded

**Ambiguous**: the request does not say what happens when a person agrees to some documents and
not others.

**Chosen**: the ones agreed to are recorded and the page returns with the rest (FR-012).

**Why defensible**: the alternative throws away an agreement the person gave. The record would then
say less than what happened, and the person would have to give the same answer again.

**Revisit if**: R5 makes all enforced documents a single condition of using the site, where a
partial answer has no use.

**ADR:** none — local to this page; the specification carries it as FR-012

### D15 — "Required" and "optional" are the two words for the two kinds

**Ambiguous**: the review used both "required" and "mandatory" for a document a person cannot
continue without.

**Chosen**: "required" and "optional", everywhere on the page.

**Why defensible**: one word per meaning is what a translator needs, and the alert the review
dictated already says "required". Which documents are required is the site-wide check's to decide
(#87). The prototype fakes it.

**Revisit if**: the maintainer meant "mandatory" to be the term.

**ADR:** none — wording on one page; the glossary entry for Outstanding carries the relation to enforcement

### D16 — The view asks a method whether a document is optional, and the method says no

**Ambiguous**: the approved page marks each row required or optional and sends a person on once
nothing required is left. Which documents are required is decided by the site-wide check (#87),
which is not built, and this specification treats every outstanding document alike.

**Chosen**: `AgreementView.is_optional(document)` returns `False`. The demo project's own view
overrides it so the approved screens stay reachable, and the tests reach the optional rows the same
way. Nothing in the package stores or configures which documents are optional.

**Why defensible**: with the method answering no, the page behaves exactly as this specification
says. The alternative of leaving it out would ship approved template branches that no code can
reach and no test can render. A setting would ship a stand-in for a decision that belongs to
another feature. The method has two callers today, the demo and the tests, and is the place the
site-wide check supplies its answer.

**Revisit if**: the site-wide check lands. Its answer replaces the method's body.

**ADR:** none — a stand-in the site-wide check replaces; an ADR would outlive what it describes

### D20 — The line under the title is kept as the maintainer worded it

**Ambiguous**: the line reads "You will not be able to use the app without agreeing to all required
documents." The design review pointed out that this page stops nobody (FR-024), so the sentence
only becomes true once the site-wide check (#87) sends people here.

**Chosen**: the sentence is kept, with "required" for "mandatory". It was dictated at the review
of the prototype, and the build may not undo what was ruled there.

**Why defensible**: the page ships for the site-wide check to send people to, and the sentence
describes the site once it does. It is one translatable string, asserted by no test, and a project
can replace it. The point is raised with the maintainer when the pull request is put up for review.

**Revisit if**: this feature is released before the site-wide check.

**ADR:** none — one translatable sentence, raised with the maintainer at review

### D22 — A page of only optional documents is still drawn on a `GET`

**Decision**: `get()` redirects when the person has no entries at all, which is what "nothing
outstanding" means (FR-018). It does not redirect when every entry is optional: `post()` does,
because by then the person has had the chance to agree, and `get()` does not, because the optional
documents are still outstanding and listed.

**Why**: sending a person past documents they were never shown would make the optional ones
unreachable. The submission already treats an all-optional list as nothing required (D19).

**Revisit if**: the site-wide check decides that optional documents are not to be offered on a
visit that arrives from somewhere else.

**ADR:** none — only arises for a project whose own view marks documents optional

From 010.

### Clarifications, session 2026-10-12, in review

- **Q**: 009's page sends a person on only when nothing is outstanding. What happens to a user
  who accepts the enforced documents and leaves an unenforced one? → **A**: They are sent on
  (FR-028, FR-029). The page and the check have to agree on who may carry on, and enforcement only
  exists from this feature, so the amendment to FR-008, FR-012 and FR-018 of 009 is made here.
- **Q**: If a user with only unenforced documents outstanding is sent straight on, how do they
  ever accept one? → **A**: By opening the page with no address to return to, which shows it
  (FR-031). An address to return to means somebody was on their way elsewhere and should not be
  held up over something optional (FR-030). No address means they came to the page on purpose.
  The site-wide check never produces that case, because it only sends people who have an enforced
  document outstanding, and those are shown the page either way.

### D12 — The page that asks lets a person go once the enforced documents are accepted

*Made in review of this specification.*

**Ambiguous**: the first draft left to 009 whether its page also offers documents that are not
enforced, and assumed the page would let a user through once the enforced ones were accepted.
009 says otherwise: it sends a person on only when nothing is outstanding (its FR-008), shows
the page again after a partial agreement (FR-012), and passes straight through only a person with
nothing outstanding (FR-018). Its own decisions D1, D2 and D4 name this feature as the place where
that would be narrowed. Left alone, a user stopped over the terms who accepted them and left a
cookie policy unticked would be shown the page again and never returned.

**Chosen**: this feature amends those three requirements (FR-028 to FR-030). A person is sent on
once every enforced document outstanding for them is accepted. Unenforced documents are still
offered on the page and are never required. 009's `spec.md` is edited in the pull request that
builds this feature, not on this specification's branch.

**Why defensible**: the check and the page must give the same answer to "may this person carry
on", or the two together form a loop. Enforcement does not exist until this feature, so 009
could not have said it. The amendment changes nothing on a site where every document is enforced,
which is every site until a compliance editor switches one off (FR-032).

**ADR:** none — an amendment to one page's rule, recorded in both specifications and in docs/pages.md

### D13 — Opening the page with no address to return to shows the optional documents

*Made in review of this specification.*

**Ambiguous**: once a person with only unenforced documents outstanding is sent straight on, there
has to be some way for them to reach the page and accept one.

**Chosen**: the return address decides. With one, they are sent straight on (FR-030). With none,
the page is shown (FR-031), and after they submit it they go to the default destination whatever
they agreed to. A person with nothing outstanding at all is sent on either way, as before.

**Why defensible**: an address to return to means the person was on their way somewhere and
should not be held up over something optional. No address means they opened the page on purpose.
It needs no extra parameter and no second page. The site-wide check cannot land anybody in the
no-address case by accident, because it only sends people with an enforced document outstanding,
and they are shown the page in every case.

**Revisit if**: 009's prototype gives optional documents a place of their own, such as the list
of what a person agreed to in the account area.

**ADR:** none — local to one view's get(), documented in docs/pages.md

## Storing a submission, and deciding from the records

From 009.

### Clarifications, session 2026-10-12

- **Q**: If storing one of several acceptances fails, are the others kept? → **A**: No. One
  submission's acceptances are stored together or not at all (FR-010). The person can then be told
  one true thing, that nothing was recorded, and submitting again is harmless because FS-007 keeps
  one record per person and version.
- **Q**: A new version is published while a person is reading the old one. Which is recorded? →
  **A**: Neither (FR-005). The page never offered them the new one, so an acceptance of it would be false. The
  old one is no longer in force, so recording it would not settle anything and they would be asked
  again regardless. They are shown the page again with the version now in force.

### D5 — One submission's acceptances are stored together or not at all

**Ambiguous**: "if no acceptance was stored, the person has not agreed" covers one document. With
several, a failure could leave some stored and some not.

**Chosen**: all or none (FR-010). After a failure nothing from that submission exists, and the
person is told their agreement was not recorded.

**Why defensible**: the person can be told one true thing. A half-stored submission needs a message
that says which documents were recorded, and a second attempt that has to work out the difference.
Submitting again costs nothing, because FS-007 keeps one acceptance per person and version.

**Revisit if**: never, short of a change to what FS-007 guarantees about repeats.

**ADR:** docs/adr/0021-a-person-is-let-through-on-the-stored-acceptances-never-on-the-submission.md

### D6 — Whether a person is let through is read from the stored records

**Ambiguous**: the request says the person is "shown the page again instead of being let through
with nothing behind them", without saying what the page relies on to know.

**Chosen**: after every submission the page asks again what is outstanding for the person and
sends them on only when the answer is nothing (FR-008). This covers a failure that raised no error
(US-2, scenario 5).

**Why defensible**: the roadmap calls this "the difference between a record you can rely on and a
record that is merely usually correct". A decision taken from the submission, or from the absence
of an error, can be wrong while the records are right. A decision taken from the records cannot.

**Revisit if**: never. It is the point of the feature.

**ADR:** docs/adr/0021-a-person-is-let-through-on-the-stored-acceptances-never-on-the-submission.md

### D7 — A version replaced while a person was reading it is not recorded

**Ambiguous**: a new version can be published between a person opening the page and submitting.

**Chosen**: nothing is recorded for the replaced version, and the person is shown the page again
with the version now in force (FR-005).

**Why defensible**: an acceptance of the new version would be of wording they never saw. An
acceptance of the old one is permitted by FS-007 and would be true, but it settles nothing, since
the document stays outstanding and they are asked again at once. Leaving it out keeps the record
to answers that were worth asking for.

**Revisit if**: a project needs evidence that a person agreed to a version in its last minutes in
force.

**ADR:** none — an edge of one page, superseded in part by D19 and D21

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

### D19 — The list is not locked while a submission is processed

**Ambiguous**: FR-005 says an acceptance is recorded only while its version is still the current
version of a document outstanding for the person. A version can be replaced in the instant between
the page reading what is outstanding and the write.

**Chosen**: no lock. In that instant an acceptance of the version just replaced can be stored. The
person is still shown the page again with the version now in force, because whether they are sent
on is read from the stored records after the write.

**Why defensible**: the record is true, as D7 already holds, and nobody is let through on it.
Closing the window needs a row lock that SQLite does not have.

**Revisit if**: a project needs it never to happen. That is a database-level guarantee and a
change to FS-007.

**ADR:** none — an accepted edge of one request; ADR 0021 says why nobody is let through on it

### D21 — A changed list is judged on the entries read before the write

**Decision**: `post()` sets `changed` from the entries read at the start of the submission, by
comparing each one's version id with the submitted `listed` values. The second read, after the
write, decides only whether the person is sent on. A failed write is drawn as `failed` and is
not judged for `changed`.

**Why**: the first read is the list the submitted versions were matched against, so `changed`
says exactly that something the person was shown no longer matched what is in force. It follows
the order the plan gives the steps. A version replaced in the instant of the write (D19) is not
seen by this check; the second read still keeps the person on the page, with `missing`.

**Revisit if**: the page lists documents in more than one place, or a submission can carry more
than one list.

**ADR:** none — an implementation detail of one notice on one page

## The destination

From 009.

### Clarification, session 2026-10-12

- **Q**: Where does a person go when no destination was given, or the one given cannot be used? →
  **A**: To a default the project can set, with one supplied by the package that works when
  nothing is set (FR-016, FR-017). A destination on another site is never followed, because the
  address could be written by anybody who builds a link to the page.

### D8 — The destination is restricted to the same site, with a default the project sets

**Ambiguous**: "they carry on to wherever they were going" does not say what happens when no
destination was given, or when the one given is unusable.

**Chosen**: only an address on the same site is followed. Anything else, a missing one, or the
page's own address, is replaced by a default the project can set, and the package supplies one
that works with no setting (FR-016, FR-017).

**Why defensible**: the destination arrives in the request, so anybody who builds a link to the
page can write it. Following it to another site would let the page be used to send people
anywhere. The name of the setting and the default's value are left to the plan.

**Revisit if**: a project needs to return people to another of its own domains.

**ADR:** none — Django's own host check applied to one parameter; documented in docs/pages.md

### D9 — A person with nothing outstanding is sent straight on

**Ambiguous**: "a person with nothing outstanding never sees any of this" could be met by the page
answering "not found", by an empty page, or by sending the person on.

**Chosen**: they are sent on to their destination, or the default (FR-018).

**Why defensible**: a developer can then send everybody to the page without checking first, and R5
can rely on the same behaviour. "Not found" would break a link a project legitimately made, and an
empty page is the thing the request says nobody should see.

**Revisit if**: never, unless R5 needs a different answer for accounts it lets past.

**ADR:** none — one redirect on one view; documented in docs/pages.md

## Where the page lives, and what links to it

From 009.

### D11 — Nothing else in the package links to the page

**Ambiguous**: the account area's list (FS-009) already tells a person when a newer version is in
force that they have not accepted, and its spec says the asking page "may link from this page".

**Chosen**: no link is added here. The list and the document pages are unchanged.

**Why defensible**: the request does not ask for it, and it is one link that can be added to
FS-009's spec on its own once the page exists. Adding it here would change a delivered feature
inside a specification about another.

**Revisit if**: the prototype shows the page is too hard to find before R5 is delivered.

**ADR:** none — a link that was left out; nothing was built

### D12 — The page is served with the package's other pages, and its address is reserved

**Ambiguous**: the request does not say where the page lives.

**Chosen**: beside the document pages, under whatever prefix the project mounts them at. No
document may take the slug that would collide with it (FR-021, FR-022). The address itself is left
to the plan.

**Why defensible**: it is how FS-009 placed its list, and the same refusal already exists for that
address. The page is not part of the account area: a person is sent here on their way somewhere
else, and it does not belong in a menu.

**Revisit if**: the package gains enough fixed addresses that a prefix no slug can match becomes
cheaper than a growing set of reserved slugs, which 008's D3 already anticipates.

**ADR:** none — follows 008's decision on the list's address, which carries the reasoning

## What changed since a person last agreed

From 009.

### Clarifications, session 2026-10-26

- **Q**: Whose summaries does a person see? → **A**: Those of every version published since the
  version of the document they last accepted, newest first, so a person two versions behind
  learns both changes (FR-027). Versions with no summary are skipped (FR-028).
- **Q**: Does a person agreeing to a document for the first time see a summary? → **A**: No
  (FR-029). A summary says what is different from a version they agreed to, and they have agreed
  to none.

From 014.

### Clarification, session 2026-10-26

- **Q**: When a person accepted several versions of a document, which one is compared with the
  version in force? → **A**: The newest one they accepted (FR-015, FR-016). It is the last wording
  they agreed to, so its comparison with the version in force is exactly what they have not agreed
  to.

### Clarification, session 2026-10-27 (review of the prototype)

- **Q**: How detailed is the wording of a link to a comparison? → **A**: Generic, the same wherever
  it appears. The versions it compares are shown on the comparison itself.

### D2 — The summary of what changed is a sibling, and nothing here depends on it

**Ambiguous**: the request opens by contrasting itself with the summary, and both serve R6.

**Chosen**: the summary written by whoever prepares a version is #132, built separately. This
feature does not show it, place itself beside it, or assume it exists.

**Why defensible**: the two answer different questions (what the editor chose to say, and exactly
what changed) and can ship in either order. Coupling them would make whichever is built second
reopen the first.

**Revisit if**: both are in place and the page asking to agree needs one arrangement for the two.
That is a question for the later of the two to settle on its prototype.

**ADR:** none — a scope boundary between two pieces of work; nothing in the code depends on it

### D6 — The person's comparison starts from the newest version they accepted

**Ambiguous**: a person may have accepted several versions of one document.

**Chosen**: the newest one they accepted, against the version in force (FR-015, FR-016, FR-019).

**Why defensible**: that is the last wording they agreed to, so its difference from the version in
force is exactly what they have not agreed to. Comparing from their first acceptance would mark
changes they already agreed to.

**ADR:** none — a rule of two pages, stated in the spec (FR-015, FR-016); nothing else inherits it

### D7 — "Anyone looking at a person's record" is the person themselves

**Ambiguous**: the request does not name the pages.

**Chosen**: the account area's list (FS-009), read by the person, and the page asking to agree
(FS-008), where a person who last agreed several versions ago is asked again, which is the case the
request leads with. The page staff use to produce everything held about a person (FS-010) offers no
comparison: the maintainer ruled it out on reviewing the prototype, and asked instead for each
acceptance's version number there to link to that version's page in the admin. The copy a person
downloads (FS-012) is left alone: it is a file read away from the site, and a link from it into the
site would date it.

**Why defensible**: a person's own record is where the question "what changed since I agreed" is
asked. Staff can open any comparison from the document's page if they need one.

**ADR:** none — which pages offer a comparison is the spec's scope, not an architectural rule

### D10 — The specs of the pages that gain an offer are edited when this is built

**Ambiguous**: 008 says its list "offers no way to accept" a newer version, and 009 says a
summary of what changed "is R6". Neither mentions comparisons.

**Chosen**: this spec states what each of those pages offers. When the feature is built, the scope
lines of 004, 006, 008 and 009 that describe what their pages show are brought up to
date in the same pull request, so each still reads as current. #132 is editing 002 and 009 at
the same time, and the later of the two to merge reconciles 009.

**ADR:** none — a documentation task carried out in this pull request

### D12 — Links to a comparison are worded the same everywhere

**Chosen**: every link that opens a comparison uses one short, generic wording, with no version
numbers in it. Ruled by the maintainer on reviewing the prototype ("far too detailed").

**Why defensible**: the comparison itself names both versions, so the link needs to say only where
it leads.

**ADR:** none — a wording ruling local to four templates

## Enforcement

From 010.

### Clarifications, session 2026-10-12

- **Q**: Is a new document enforced or not when nobody chooses? → **A**: Enforced (FR-010). The
  check itself is off until a developer adds the middleware, so this default stops nobody on its
  own. A developer who switches the check on expects it to do something, and a default of not
  enforced would leave the site looking protected while stopping nobody. The compliance editor
  switches it off for the documents that should not stop people, such as a cookie policy.
- **Q**: Does switching enforcement off remove a document from what a person has outstanding? →
  **A**: No (FR-012). Outstanding stays the answer for every document people agree to, as ADR 0009
  already decided. The check narrows it to enforced documents, and that narrower answer is
  available from code (FR-015).

### D2 — A new document is enforced

**Ambiguous**: the issue says publishing without enforcing is ordinary, and the glossary says off
is a legitimate answer. Neither says which a new document is.

**Chosen**: enforced, and existing documents become enforced on upgrade.

**Why defensible**: the middleware is already the deliberate switch, so this default stops nobody
until a developer acts. Once they do, a default of not enforced would fail silently: the site
looks protected and stops nobody, in a package whose essential goal is that a person is asked
before they continue (G3). The opposite failure, a document stopping people it should not, is
visible within minutes and fixed with one tick in the admin.

**Revisit if**: projects report being surprised by a cookie policy stopping their users on the day
they add the middleware. A warning on the publish confirmation page would be the next step, and is
a change to FS-002's page, not part of this feature.

**ADR:** docs/adr/0023-enforcement-is-set-on-the-document-and-a-new-document-is-enforced.md

### D3 — Enforcement does not change what is outstanding

**Ambiguous**: whether a document that is not enforced still counts as outstanding.

**Chosen**: it does. The check uses a narrower answer, enforced documents outstanding, which is
also available from code.

**Why defensible**: ADR 0009 already decided that outstanding carries no enforcement policy and
that the code which stops a request does the filtering. The account area and any later view of who
has agreed to what want the unfiltered answer. The issue says the same thing in its own words: an
outstanding acceptance "is left for them to give in their own time".

**ADR:** docs/adr/0023-enforcement-is-set-on-the-document-and-a-new-document-is-enforced.md

## Submissions, requests for part of a page, and a misconfigured check

From 010.

### Clarification, session 2026-10-12

- **Q**: What happens to a form submission, or to a request for part of a page, from a user who is
  being stopped? → **A**: Both are stopped. A submission is redirected without a return address,
  because visiting the address again would not repeat it (FR-004). A request for part of a page
  takes the user to the page that asks as a whole page (FR-007). Letting either through would be
  the forgotten view this feature exists to close.

### D8 — Submissions and requests for part of a page are stopped too

**Ambiguous**: the issue says "whatever they were trying to open" and does not mention a form
submission, or a request a page makes for part of itself.

**Chosen**: both are stopped. A submission is redirected without a return address. A request for
part of a page takes the user to the page that asks as a whole page.

**Why defensible**: letting either through would leave a way to keep using the site without
agreeing. A submission's address is not passed on because visiting it would not repeat the
submission and may not answer at all. django-mvp offers views that answer htmx requests for parts
of a page, so without FR-007 the page that asks would appear inside the page the user was on.

**ADR:** none — how one class answers two kinds of request, documented in docs/enforcement.md

### D16 — Only an htmx request is recognised as a request for part of a page

*Made in planning.*

**Ambiguous**: FR-007 speaks of "a request for part of a page". Nothing marks such a request in
general.

**Chosen**: a request carrying `HX-Request: true` is answered with an `HX-Redirect` header and no
return address. A boosted link, which is an htmx `GET` for a whole page, keeps its return address.
Any other request made by a script gets the ordinary redirect.

**Why defensible**: htmx is what django-mvp's own views offer for partial requests, and its header
is the only dependable signal. The address of a fragment is not somewhere to return a person to, so
none is passed (FR-004). The documentation says what a project using another library sees.

**Revisit if**: django-mvp adopts another way of loading parts of a page.

**ADR:** none — follows what django-mvp offers today and is expected to change with it

### D9 — A misconfigured check is reported, not left to loop

**Ambiguous**: the issue does not say what happens when the middleware is added but the page that
asks is not mounted, or the middleware is placed where the signed-in user is not yet known.

**Chosen**: the project's checks report it and name what to change (FR-009).

**Why defensible**: the alternatives are a redirect to nowhere for every user, or a check that
quietly stops nobody. Both are the kind of failure a developer finds in production.

**ADR:** docs/adr/0024-the-site-wide-check-is-a-middleware-and-is-off-until-a-project-lists-it.md

## What stays reachable

From 010.

### D4 — What stays reachable by default

**Ambiguous**: the issue names "the page that asks, the documents themselves, signing out".

**Chosen**: every address the package serves (which covers the page that asks, the document pages
and the list of what a person agreed to), the address that signs a person out, and the site's
static and media files. The admin is not on the list.

**Why defensible**: static files are needed or the page that asks renders unstyled wherever the
application serves them itself, as in development. Covering all of the package's addresses avoids a
list that has to be extended each time the package gains a page. The admin stays checked because
staff are users too, and a project that wants otherwise adds one line or grants the permission.
How the sign-out address is found is for planning. django-mvp registers it under a known name, and
a project with its own sign-out lists the address.

**ADR:** none — a list of defaults, described in docs/enforcement.md and expected to grow

### D5 — A project adds addresses, not views

**Ambiguous**: "a project should be able to add its own" could mean a list of addresses, a
decorator on a view, or both.

**Chosen**: a list of addresses in the settings. Each covers itself and everything beneath it.

**Why defensible**: the issue speaks of addresses, and a list also covers views the project does
not own, such as a payment callback in a third-party package, which a decorator cannot. One
mechanism is enough (Article II).

**Revisit if**: projects ask to exempt a single view of their own without knowing its address. A
decorator in the manner of Django's `login_not_required` is the obvious addition.

**ADR:** docs/adr/0024-the-site-wide-check-is-a-middleware-and-is-off-until-a-project-lists-it.md

### D20 — US-1: what the check treats as absent, and how "beneath" is read

**Decision**: a remembered finding counts only when the time since it was made is zero or more and
under sixty seconds, so a value dated in the future is treated as absent along with one that is not
a number. `STATIC_URL` and `MEDIA_URL` are compared a path segment at a time: `/static/` covers
`/static` and `/static/a.css`, and does not cover `/staticfiles/a.css`. A scheme-relative value such
as `//cdn.example.com/static/` is taken as an address on another host and covers nothing.

**Why**: a finding the clock says was made later than now cannot have been written by this check
and would otherwise be believed for as long as it stayed in the future. A plain prefix test would
let a path that only starts like the static prefix through. `urlsplit()` reads `//host/path` as a
host, so the same rule that excludes `https://cdn.example.com/static/` excludes it.

**Revisit if**: a project runs several servers whose clocks disagree by more than the delay. Their
people would be asked on each request instead of once a minute; nobody is let past by it.

**ADR:** none — edge handling inside one method, covered by tests

## Letting accounts past

From 010.

### Clarification, session 2026-10-12

- **Q**: Is the permission that lets accounts past one the package provides, or one the project
  names? → **A**: One the package provides (FR-019). An administrator grants it to a group in the
  admin with no deploy, and there is no setting to get wrong. It is checked the way Django checks
  any permission, so a superuser holds it.

### D6 — Let past by name in the settings, or by a permission the package provides

**Ambiguous**: "either by name or by holding a permission" leaves open what a name is and whose
permission it is.

**Chosen**: names are the value an account signs in with, listed in the settings. The permission
is one the package provides. It is checked as Django checks any permission, so a superuser is let
past.

**Why defensible**: a fixed permission needs no setting and is granted to a group in the admin
with no deploy. A list of names suits the accounts a developer creates deliberately, such as a
monitoring account or a test account. Special-casing superusers out of an ordinary permission
check would surprise a Django developer more than letting them past, and it means the person who
can repair a misconfigured document is never locked out of the admin.

Being let past records nothing (FR-020). An acceptance is evidence that a person agreed, and
nobody agreed.

**ADR:** none — two settings-level conveniences on one class; the cost rule that matters is in ADR 0025

### D15 — An account let past by the permission is asked about on every request

*Made in planning.*

**Ambiguous**: FR-021 says deciding whether an account is let past is covered by the delay. US-5
scenario 5 says an account whose permission is taken away is redirected on its next request.
Remembering that an account was let past would break the second.

**Chosen**: the permission is asked only of a user the outstanding query has just said would be
stopped, and the answer is not remembered. A user with nothing enforced outstanding is found clear
before the permission is ever read, so for them it costs nothing (US-5 scenario 6).

**Why defensible**: both statements hold as written. The cost falls only on a permission holder
who has an enforced document outstanding, which lasts until they accept it. An account named in the
settings costs nothing at all, and the documentation recommends that for automated accounts.

**Revisit if**: a site lets a large group past by the permission and never has them accept.

**ADR:** docs/adr/0025-the-check-remembers-only-that-a-user-is-clear-and-keeps-it-in-the-session.md

## The delay, and where the finding is kept

From 010.

### Clarification, session 2026-10-12

- **Q**: How soon after a version is published must people be stopped? → **A**: Within a delay the
  project sets, one minute or less by default, with nothing as a permitted value (FR-022). Checking
  the database on every request is the cost the issue rules out, and stopping people at the exact
  instant of publication would need shared infrastructure the package cannot assume a project has.
  Only the finding that nothing stops a user is remembered (FR-023), so the delay never sends
  somebody who has just agreed back to the page, and never lets through somebody whose acceptance
  failed.

### D7 — A short delay instead of a query on every request

**Ambiguous**: "none of this should make every page slower" does not say what may be traded for
it.

**Chosen**: the finding that nothing stops a user is remembered for a delay the project sets, one
minute or less by default, with nothing permitted. A user who is being stopped is always checked
afresh.

**Why defensible**: the only alternatives are a database query on every request, which the issue
rules out, or a store shared by every process that is invalidated on publication, which the
package cannot assume a project runs. Comparable packages make the same trade with a cache
lifetime. Remembering only the clear answer keeps the two guarantees that matter: somebody who has
just agreed is let through at once, and somebody whose acceptance failed never is (FR-023).
Deciding whether an account is let past falls under the same rule, because checking a permission
costs queries of its own. Where the finding is kept is for planning.

**ADR:** docs/adr/0025-the-check-remembers-only-that-a-user-is-clear-and-keeps-it-in-the-session.md

### D14 — The finding is kept in the session

*Made in planning.*

**Ambiguous**: decisions.md D7 leaves open where "nothing stops this user" is remembered.

**Chosen**: in the user's session, as the time the finding was made.

**Why defensible**: the specification assumes Django's sessions, and telling a signed-in user from
a visitor already loads the session, so reading the finding costs no further query. Signing in as somebody else and signing
out both flush the session, so the finding never passes between accounts. The cache framework's
default backend is per-process, which would make the delay depend on which worker answers.

**Revisit if**: a project runs without sessions.

**ADR:** docs/adr/0025-the-check-remembers-only-that-a-user-is-clear-and-keeps-it-in-the-session.md

## How the feature was built

From 009.

### D13 — The page is prototyped before it is planned

**Ambiguous**: whether this feature needs its screen looked at before the implementation is
planned.

**Chosen**: yes. How several long documents and their requests to agree are arranged on one page,
and how a failure is announced, are judgements of the eye. The specification fixes no wording and
no appearance, and the last assumption in `spec.md` says so.

**Why defensible**: it is a new page with a form on it, and the feature exists to serve G5, which
no test can assert. 008 went the same way, and its prototype changed the specification.

**Revisit if**: never for this feature.

**ADR:** none — about how this feature was delivered, not about the package

### D18 — The foundational task was done without handing it on

**Chosen**: the removal of the prototype's untested Python (T001) was done directly.

**Why defensible**: it deletes code and widens one list in an existing test, with no design in it,
and the first story built needs a green base to start from.

**ADR:** none — about how one task was carried out

### D23 — One US-1 test was given an outstanding document

**Ambiguous**: a US-1 test asserted that a notice and a draft are not listed by opening the page
for a person with nothing outstanding and reading an empty list. US-4 answers that request with a
redirect (FR-018), so there is no list to read.

**Chosen**: the test gives the person one outstanding document and asserts the list holds exactly
that one. Whoever built US-4 reported the conflict and left the test alone; the edit was made
when the conflict was reviewed.

**Why defensible**: the test still fails if a notice or a draft is listed, which is what it is
for. It was written before the redirect existed and relied on a state the specification says is
never drawn.

**ADR:** none — a correction to one test

### D24 — One 008 slug test lost the case this feature reverses

**Ambiguous**: an 008 test lists slugs that merely resemble the reserved one and must stay
valid. One of them was `agree`, which this feature reserves.

**Chosen**: that case became `agree-to-terms`. Whoever built US-5 reported the conflict and
left the test alone; the edit was made when the conflict was reviewed.

**Why defensible**: the test's subject is that a slug containing a reserved one is not itself
refused, and it still says so for both reserved slugs. Refusing `agree` is asserted by a new test.

**ADR:** none — a correction to one test

From 010.

### D11 — No design prototype

**Chosen**: the feature is built without one.

**Why defensible**: it adds no screen. The page a person is sent to belongs to issue #86. What
this feature shows is one field on the admin's document form and one column in its list, both in
places the admin already has for them.

**ADR:** none — a note on how this feature was built, nothing downstream inherits it

### D17 — The stories are built in dependency order

*Made in planning.*

**Chosen**: US-2, then US-1, then US-3, then US-4 to US-6 in one piece of work.

**Why defensible**: the check asks a question only the field can answer, so the field comes first.
US-4, US-5 and US-6 each add one setting to the same class and the same documentation page, and
building them apart would have three pieces of work editing the same two files.

**ADR:** none — the order this feature was built in, nothing downstream inherits it

### D18 — What the design review changed, and what it did not

*Made after the design review.*

**Changed in the plan**: one 009 test is removed, because it records the rule FR-030 replaces
(T001). An unset `MEDIA_URL` covers nothing, since Django returns it as the site root. The demo
lists no reachable address, because its landing page is the site root. The finding is stored as the
time it was made, a number. A boosted htmx link keeps its return address. A third system check
refuses a string where either list setting wants a list. Tests that could only fail by renaming a
key, or that restated `list_display`, are replaced by tests of what happens.

**Kept**: the settings are named `..._EXEMPT_USERS` and `..._EXEMPT_URLS`, though the specification
says "let past" and "kept reachable". *Exempt* is the word Django projects already use for a list
of this kind in their settings, and the documentation uses the specification's words to explain
them.

**Why defensible**: every change is an edit to the plan or a task, made before any code exists.
None alters what the specification asks for.

**ADR:** none — a record of plan edits; each lasting one is in an ADR or the documentation

### D19 — US-2: how the demo seed marks House rules, one existing test, and a page outside the tasks

**Decision**: `seed_demo` marks House rules as not enforced with an `update()` at the end of
`handle()`, beside the one that makes Delivery information a notice, rather than passing the choice
when the document is created. `tests/test_models.py::TestDocument::test_document_holds_no_wording`
lists the concrete fields of `Document`, and gained `enforced` (T020).

**Why**: a demo seeded before the field existed already holds House rules, and creating it with the
choice would skip it ("already seeded"). The `update()` reaches both. The test exists to show that
no field of a document holds wording, and a boolean holds none.

`docs/authoring.md` is edited too, though no task names it: its page on the documents list and a
document's form would otherwise leave out the new column and field.

**Revisit if**: the test is changed to say what it is for in a way that does not list every field.

**ADR:** none — demo seed data and one test's list of fields

### D21 — US-1: where the middleware's tests get their addresses, and one paragraph of pages.md

**Decision**: `tests/test_middleware.py` is its own URLconf (`pytest.mark.urls(__name__)`, as
`tests/test_admin.py` does), and the one case that needs the page that asks routed outside the
package's namespace has a small module of its own, `tests/urls_own_agree_page.py`, beside
`urls_mvp_only.py`. `tests/urls.py` and `tests/settings.py` are unchanged. The middleware is kept
to `__init__`, `__call__` and `is_reachable()`. One paragraph of `docs/pages.md`, which said
nothing in the package sends anyone to the page that asks, now says a person is sent to it from
any address only when the project lists the middleware.

**Why**: the routes the check is asked about (a plain view that records being called, a static
and a media path, a project's own sign-out) are only the check's tests' business, and adding them
to the shared URLconf would give every other test module addresses it does not use. The plan
names exactly `__init__`, `__call__` and `is_reachable()` for the class, and each further public
name has to be quoted in a docs page. The `docs/pages.md` sentence became false with this story
and the docs the story touches have to be true when it lands.

**Revisit if**: the shared URLconf gains routes of its own that these tests could use instead.

**ADR:** none — where one test module keeps its routes

### D22 — What the code review changed, and one finding left as it is

*Made after the code review, which approved with one medium and three low findings.*

**Changed**: a site served under a path prefix no longer has every address made reachable by an
unset `MEDIA_URL` (T021). Two behaviours the documentation states gained the tests that fail
without them (T022). An interval that is not a number is reported by a system check instead of
raising on every signed-in request (T023). The fixes were made directly, without handing them to
another builder: each is a line or two with its test beside it.

**Left**: a project that lists its own subclass of `AgreementMiddleware` gets none of the system
checks, because they look for the class by its dotted path. The class is built with no hooks for
subclasses and the documentation offers none, so there is nobody to check on behalf of.

**Revisit if**: the documentation ever tells a project to subclass the middleware.

**ADR:** none — a record of review fixes, each covered by a test

## Where the code differs

Checked against the code at the source commit. Each item names the material above that no longer matches, what the code does instead, and why where history shows it.

### When the page lets a person go

- **A person is sent on once nothing enforced is outstanding, not once nothing is** (009's D2, "The person is sent on when nothing is outstanding"; D6, "sends them on only when the answer is nothing"; D9; the clarification on agreeing to part of the list; research "Required and optional rows", "Until it is, every outstanding document is required"). 010 amended 009's FR-008, FR-012 and FR-018 (010's D12 and D13). `AgreementView.post()` (`mvp_compliance/views.py`) sends the person on when every entry left after the write is optional; `AgreementView.get()` sends them on when nothing is required and either nothing is outstanding or the request carries `next`. On a site where every document is enforced this is the rule 009 wrote.
- **`is_optional()` reads the document's enforcement** (009's D16, "`AgreementView.is_optional(document)` returns `False`"; research "Required and optional rows", "The view asks one method, per document, whether it is optional, and the method answers no. The demo project overrides that method in its own view"). `AgreementView.is_optional()` returns `not document.enforced`, as 010's research ("The demo") planned. The demo's `DEMO_OPTIONAL_DOCUMENT_SLUGS` setting and its `is_optional()` override are gone; `seed_demo` marks House rules as not enforced (010's D19), and `demo/views.py` keeps only `DemoAgreementView.record_agreed()`, which fails for one demo account so the failed write can be seen.
- **The line under the title** (009's D20). `AgreementView.get_page_lead()` reads "You will not be able to use the app without agreeing to all required documents." when anything on the page is required and "Agreeing is optional." otherwise. Issue https://github.com/django-mvp/django-mvp-compliance/issues/205 reports that the first is untrue on a site without the middleware, together with the disabled button that does not say why, every toggle being named "I agree", and "Version" written two ways.

### What the page lists

- **Required entries come first, each group in name order** (009's FR-014, in the clarifications' "order the document pages list them in"). `AgreementView.get_entries()` reads the documents `order_by("name")`, the order the document pages' list uses, and then sorts the entries so the required ones come before the optional ones, as the approved prototype set out ("Required documents come first, optional ones after, and each kind keeps the order the document pages use"). With every document enforced the order is the document pages' order. `docs/pages.md` and the template's context say "required first".
- **The page costs four queries for its documents, not two** (009's research "Knowing the record was written", "the page costs two queries for its documents whatever their number"). `get_entries()` adds one query for the person's acceptances of the listed documents, for the comparison link (014's research "The sketch"), and one for the summaries since the last acceptance (`Version.objects.published().since_last_accepted_by()`). The count still does not grow with the number of documents, which `tests/test_views.py::TestSeveralOutstanding::test_the_query_count_of_opening_the_page_does_not_grow_with_the_documents` holds.
- **A pending version is never listed** (009's research and decisions, written before a version could be locked for translation). `outstanding_for()` asks for a version in force, so a document whose only version is pending (FS-003) is not listed and a submission naming a pending version records nothing (`tests/test_views.py::TestPendingIsNotAgreedTo`).

### Storing a submission

- **The batch write opens its own transaction** (009's research "One submission stored together or not at all", "the view's `transaction.atomic()` is what keeps FR-010"). Django's `bulk_create()` writes inside `transaction.atomic(savepoint=False)`, so `Acceptance.objects.record_many()` (FS-007) keeps a batch whole on its own. `AgreementView.post()` still calls `record_agreed()` inside `transaction.atomic()`, which is what keeps a project's own `record_agreed()` override whole as well.
- **On MySQL and MariaDB the batch write can drop a row silently** (009's research "Recording several acceptances at a cost that does not grow", which names SQLite, PostgreSQL and Oracle). Issue https://github.com/django-mvp/django-mvp-compliance/issues/204 covers it; FS-007 carries the same note.

### The page's address

- **Five slugs are reserved, not two** (009's research "The address and the slug", which adds `agree` beside `agreed`; D12). `Document.RESERVED_SLUGS` is `agreed`, `agree`, `data`, `delete` and `deleted`, the last three added by the pages for a copy of a person's data and for deleting an account (FS-001).

### The site-wide check

- **Every page the package serves is kept reachable, but the pages a person confirms who they are on are not** (010's D4, "every address the package serves (which covers the page that asks, the document pages and the list of what a person agreed to)"; research "Which addresses stay reachable"). `AgreementMiddleware.is_reachable()` lets through any address in the `mvp_compliance` namespace, which now also covers the comparison, the copy of a person's data and the deletion pages. Both of the last two first send the person to django-allauth's confirmation page, which is not kept reachable, so a stopped person cannot reach them. Issue https://github.com/django-mvp/django-mvp-compliance/issues/197 covers it, and the list in `docs/enforcement.md` that names only a document's page and the agreed list.
- **Four system checks, not three** (010's research "Reporting a misconfigured check", "Three errors"). `check_agreement_middleware()` (`mvp_compliance/checks.py`) also reports `mvp_compliance.E004` for an interval that is not a number, added after the code review (010's D22). `docs/enforcement.md` still says "three misconfigurations"; issue https://github.com/django-mvp/django-mvp-compliance/issues/197 covers that line, and issue https://github.com/django-mvp/django-mvp-compliance/issues/199 the values the checks do not catch: an interval that is infinite or negative, `None` for a list setting, an entry of `/` or one without a leading slash, and a default destination naming a URL that does not reverse.
- **Writing the finding makes a session's lifetime sliding** (010's research "Where 'nothing stops this user' is remembered", "Writing the key marks the session modified, so it is saved once"; D14). Saving the session sends its cookie again with a new expiry, so an active session never ends, and the finding does not record whose it is. Issue https://github.com/django-mvp/django-mvp-compliance/issues/198 covers both, and that the answers sending a person to the page can be cached.
- **A script's submission is told it succeeded, and a request authenticated in the view is never checked** (010's D16, "Any other request made by a script gets the ordinary redirect"; research "A request for part of a page"). A `fetch()` that is stopped follows the redirect and receives the page that asks with a `200`; Django REST framework and similar stacks set the user after every middleware has run, so `request.user` is anonymous when the check runs. Issue https://github.com/django-mvp/django-mvp-compliance/issues/200 covers both.
- **Names in `MVP_COMPLIANCE_AGREEMENT_EXEMPT_USERS` are compared exactly, and outlive the account** (010's D6, "names are the value an account signs in with"). `AgreementMiddleware.__call__()` compares `user.get_username()` with the list as written. Issue https://github.com/django-mvp/django-mvp-compliance/issues/199 covers the case and a name freed by a deleted account.
