# FS-010 decisions

Built from:

- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/004-producing-everything-held/decisions.md (the whole file: the opening, D1 to D16 and "Scope raised and left out")
- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/004-producing-everything-held/spec.md (its Clarifications, session 2026-09-21, every question and answer)
- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/014-comparing-versions/decisions.md (D13 and D15, and D7, which FS-005, FS-008 and FS-009 also carry)
- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/014-comparing-versions/spec.md (its Clarifications, session 2026-10-27: whether the staff page offers a comparison, which FS-005 also carries)
- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/005-announcing-a-version-published/decisions.md (D4, which FS-006 also carries)

Each section below keeps its own numbers. A D-number, and an FR-, SC- or US-number, belongs to the old specification named in its section's "From" line: 004 (producing everything held about one person's acceptances), now FS-010, the main source; 014 (comparing two versions of a document), now FS-005 apart from the offers on the agree page (FS-008) and in the account area (FS-009) and the staff page's link to a version (FS-010, its share here); 005 (announcing that a version was published), now FS-006, whose D4 FS-006 also carries. A T-number names a task in that specification's task list. Two sections may carry the same D-number when they come from different old specifications; the "From" line above them says which. Where the text names an old specification in its "FS-0NN" form and means a subject the package has now, it carries the new number of the specification that holds that subject (old 003, the acceptance record, is FS-007); where it means the old specification itself, the prefix is dropped. In 004's research, R1 to R8 heading a section, and "R2 answers which" at the end of R1, name its own sections; every other R-number (R3, R8, R9, R10, R11 in the text) is an item of `docs/ROADMAP.md`, so "the cookie choices in R8" is the roadmap item and not the section on the client address. An "Article" is an article of `CONSTITUTION.md`, numbered as it was when the section was written. A file the text names beside it (`spec.md`, `plan.md`, `tasks.md`, `sketch.md`) belonged to the old specification's own folder. Issue and pull request numbers are this repository's: #21 is the issue 004 was written for, #22 the issue on erasing a person's records (closed as rejected), #52 a proposed section listing the versions a person published (closed as not planned), and #133 the issue 014 was written for. File and line references point at the code, and at Django's source, as they stood when each section was written; what the code does now is in "Where the code differs" at the end of this file.

## How these decisions were taken

From 004.

Rationale too long to sit inside `spec.md`, and the record of every ambiguity resolved without
escalating it. Each entry names what was unclear, what was chosen, and why the choice is
defensible.

## One answer about a person

From 004.

### Clarifications, session 2026-09-21

- **Q**: Is this the package's single answer about a person, or a report about acceptances that
  R8 and R9 will each duplicate for their own records? → **A**: The single answer (FR-017). Built
  now over acceptances because that is all the package holds, and shaped so cookie choices join it
  when R8 arrives. The maintainer's ruling. The alternative leaves a site with two or three places to look for
  what one person consented to, which is the problem this feature exists to remove.

### D1 — One answer about a person, not a report about acceptances

**Ambiguous**: R3 asks for a person's *agreements* to be producible, which reads as a report about
acceptances. But R8 will hold cookie choices and R9 will show a person their own consent, and both
are answers about the same person. Either this feature is the package's one answer and those join
it, or it is the first of three.

**Chosen**: the package's one answer about a person, built now over acceptances because that is all
the package holds.

**Why defensible**: the maintainer's ruling, and it is the reading the constitution already implies. A site
fielding a request wants what is held about this person, not what is held about this person in each
of the package's subsystems. Three places to look is how a partial answer gets handed over by
accident, which Article XIII singles out as worse than no answer. The cost is one requirement's
worth of structure now (FR-017) against a surface that R8 would otherwise have to either duplicate
or retrofit onto, with real records already in it.

What this deliberately does not mean: no abstraction is built today for records that do not exist.
The requirement is that adding a kind of record does not change what the answer is, which is a
constraint on the design rather than a licence to build a plugin system for one caller.

**ADR:** none — the requirement it settles is in the specification; ADR 0012 records the design that delivers it.

### D9 — The answer holds sections, not a list of acceptances

**Ambiguous**: FR-017 requires a further kind of record to join without the answer's shape
changing, while D1 forbids building an abstraction today for records that do not exist. Those pull
in opposite directions and the line between them is a design choice.

**Chosen**: the answer is a subject and a tuple of sections; a section is a heading, its entries,
and the partial that renders them. Today exactly one section is built.

**Why defensible**: it is the literal content of FR-017 at close to no cost. An answer shaped
`{subject, acceptances}` changes shape the day cookie choices arrive, and so does every consumer
that walked it — the retrofit the requirement exists to prevent. What D1 forbids is a registry, a
hook or an entry point, and there is none: the function that builds the answer names each kind it
knows about, nothing can register into it, and FR-018 is the reason.

**ADR:** docs/adr/0012-the-answer-is-sections-not-a-list-of-acceptances.md

## Who may produce it

From 004.

### Clarification, session 2026-09-21

- **Q**: Who is the audience, and does the person themselves use this? → **A**: Whoever is fielding
  the request, gated on a permission of its own (FR-011). The person's own view of what they agreed
  to is R9, which reads the same facts for a different audience and cannot share this permission.

### D2 — Producing an answer is a privileged act with a permission of its own

**Ambiguous**: R3 says nothing about who may produce the answer, and the obvious reading is that
anybody who can already reach the site's staff surfaces can.

**Chosen**: a permission of its own, held by nobody by default.

**Why defensible**: this is the one place in the package where one person's consent history is
assembled and handed over, which makes it the highest-value surface here by some distance. Reusing
whatever permission governs editing documents would give every compliance editor the ability to
pull any member of the public's record, which is a different job with different risk. Held by
nobody by default because a permission that arrives switched on is one nobody decided to grant.

Refusals reveal nothing about whether the named person has records (FR-013), because a refusal that
distinguishes the two turns the surface into a way of confirming that a given person uses the site.

**ADR:** docs/adr/0011-producing-what-is-held-is-an-admin-page-behind-its-own-permission.md

## Where the page is, and its one route

From 004.

### D6 — The answer's form is left to planning

**Ambiguous**: R3 says "a form a person can actually be shown", which could mean a page, a
downloadable file, or a command an operator runs.

**Chosen**: the specification fixes the properties and not the mechanism: it can be handed to
somebody, it carries the wording in full, it is the same twice, and it is reachable only with the
permission.

**Why defensible**: every one of those properties is testable and none of them depends on the
choice of mechanism, while the choice itself depends on things best decided with the data model in
front of you. Fixing it here would be specification drifting into planning, and the properties are
what a review would check either way.

**ADR:** none — superseded inside this feature by D7 and D8, which fix the form the specification deferred.

### D7 — The page is in the admin, on a proxy model that carries no table

**Ambiguous**: D6 left the mechanism to planning, and this package serves no address of its own —
`tests/test_app.py` asserts on main that `mvp_compliance.urls` does not exist. So there is nowhere
obvious for a page to go.

**Chosen**: the Django admin, hanging off `Disclosure`, a proxy of `Acceptance` with no fields.

**Why defensible**: the admin is the only staff surface this package has, and FS-002 already put
the authoring screens there, so this is the "somewhere they already work" the specification
assumes. A `ModelAdmin` needs a registered model, and the three real models are each wrong: the
page is about a person rather than a document or a version, and registering `Acceptance` itself
would hand everyone holding `view_acceptance` a changelist of every person's consent history —
the risk D2 exists to close, and the shape of R10, which this feature does not build.

A proxy gets its own content type, so it also gets its own permissions (verified by reading
Django 5.2.17's `create_permissions`, which resolves content types with
`for_concrete_models=False`). That is what makes `produce_disclosure` the act's permission rather
than a second meaning for one of `Acceptance`'s.

The alternative was a `urls.py` for host projects to include. It would add the first address this
package serves, contradict a test on main, and leave every consuming project responsible for
mounting it behind something.

**ADR:** docs/adr/0011-producing-what-is-held-is-an-admin-page-behind-its-own-permission.md

### D8 — One route, and it is a GET

**Ambiguous**: an answer could be a page, a downloadable file, or both, and the request could be a
GET carrying the person in the query string or a POST carrying it in a form.

**Chosen**: one page, one GET, no download.

**Why defensible**: SC-003 asks for one permission test per route with none left untested, so every
extra route is real, permanent test surface. A page already carries the wording in full and can be
printed, which is what D3 was protecting. A POST would be the wrong verb for a read that changes
nothing, and it would make "produce it twice" a resubmission rather than a reload — FR-006 is
easier to trust when re-producing an answer is refreshing the page.

The cost, accepted: the identifier appears in the request line a server logs, as every admin object
address already does.

A management command was considered and rejected. It has no request and no signed-in user, so
there is nothing for FR-012 to refuse and no honest way to satisfy SC-003 for it.

**ADR:** none — the route's shape is in ADR 0011; the choice of verb is local to one view.

### D16 — The page is the only address its model serves

**Ambiguous**: registering a model with the admin gets it Django's whole set of addresses — add,
change, delete and history — and the feature only ever meant to serve one.

**Chosen**: `get_urls()` returns the one address and never calls `super()`.

**Why defensible**: refusing the others through the permission hooks is not enough, and the review
proved it rather than argued it. Django's change view fetches the row before it checks anything, so
somebody holding only the produce permission could read any acceptance by guessing its number: one
at a time, without naming a person, without the statement of coverage an answer carries, and
without any of it passing through the function that assembles an answer. That is the browsable
history of everybody's consent that registering a proxy rather than the record itself was chosen to
prevent, handed back through a door nobody had looked at.

The permission hooks stay as they are. They are correct, and they are why somebody *without* the
permission was refused at those addresses all along — the hole was only ever open to holders.

**ADR:** none — ADR 0011 records the surface and its permission, and this is the mechanism that
makes what it says true.

**Revisit if**: a later feature needs a second address on this model, at which point the set is
declared here rather than inherited.

## Naming a person

From 004.

### D10 — A person is named by free text, resolved to a subject

**Ambiguous**: the obvious control is a picker over the site's accounts, and the specification's
own US-4 is about somebody who no longer has one.

**Chosen**: one free-text field, resolved in order: an account's login name, an account's email
address, then the text itself as the identifier the records carry.

**Why defensible**: a picker cannot express the case US-4 exists for. Falling through to the text
itself is the only way to ask about a person whose account is gone, and it makes a question about
somebody the package has never heard of land on FR-005's answer rather than an error. A second
field for the rare case would make the ordinary case worse.

The ambiguity is real and small — an account whose login name is another account's identifier
resolves as the account — so the answer reports the subject it was produced for, and a reader can
see which reading was taken.

**ADR:** none — local to the one page that looks a person up; nothing else in the package resolves free text.

### D13 — The form field is named `subject`, even though it holds free text

**Ambiguous**: `resolve_subject()` (D10) turns free text — a login name, an email address, or an
identifier a removed account's records still carry — into the subject `produce()` reads. Nothing
in the spec or plan names the field the page exposes for typing that text in.

**Chosen**: `DisclosureForm.subject`, and the same name in the query string.

**Why defensible**: the glossary term to use throughout code, tests and
commits is `subject`, and `resolve_subject(form.cleaned_data["subject"])`
in `changelist_view()` reads as what it does rather than needing a second name translated into the
first at the boundary. The field's own `label` (`_("Person")`) and `help_text` are what a reader
sees; the internal name is not user-facing text.

**Revisit if**: a future story adds a second free-text input this page reads (unlikely — D8 keeps
this to one field), where two fields both plausibly named "subject" would collide.

**ADR:** none — a name inside one form and one query string.

## What the answer carries

From 004.

### Clarification, session 2026-09-21

- **Q**: Does the answer carry the wording in full, or a reference to it? → **A**: In full
  (FR-007). The wording is the evidence, a reference can resolve to something else later, and an
  abridged answer is not an answer. The cost is that an answer can be large, which is accepted.

### D3 — The wording travels with the answer, in full

**Ambiguous**: whether each entry carries the wording served or points at where it can be read.
Pointing keeps the answer small, which matters when somebody has a dozen acceptances of long
documents.

**Chosen**: in full.

**Why defensible**: the wording *is* the evidence, which is why FS-001 fixes it at publication and
Article XII forbids producing it again later. A reference is a promise that something will still
be there and still say the same thing when somebody follows it, and the whole premise of this
package is that promises about text are worth less than the text. An answer handed to a regulator
that says "the wording is at this address" has answered nothing.

The size cost is real and accepted. An abridged answer is not evidence, so there is no version of
this that is both smaller and correct.

**ADR:** none — carrying the wording in full is a requirement of the specification, not a choice this feature made.

### D12 — The optional client address is part of the answer

**Ambiguous**: FR-003 names the document, the version and the moment. FS-007 lets a project also
record the address a request came from, off by default, and this specification is silent about it.

**Chosen**: where a record holds one, the answer carries it.

**Why defensible**: FR-001 is "everything it holds about them", and on a site that turned that
setting on the address is something it holds about them. Omitting it would be a partial answer
presented as a complete one, which Article XIII names as worse than no answer. Nothing reads the
setting at produce time — what governs the page is whether the record in front of it holds an
address, which is also what keeps records written before it was turned on looking exactly as they
did.

**ADR:** none — local to what one entry carries, and it follows from producing everything held.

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

## The link to a version, and no comparison

From 014.

### Clarification, session 2026-10-27 (review of the prototype)

- **Q**: Does the page staff use to produce everything held about a person offer a comparison? →
  **A**: No. The maintainer saw no reason for one there. The version number on each acceptance links
  to that version's page in the admin instead.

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

### D13 — The staff page links a version only for someone who may view it

**Ambiguous**: the maintainer asked for each acceptance's version on the staff page to link to the
version in the admin. That page is open to anyone holding the permission to produce what is held,
which on its own does not let them view versions (ADR 0011).

**Chosen**: the link is drawn only when the reader may view versions. Otherwise the text stays as
it was.

**Why defensible**: a link that answers "forbidden" is a broken link.

**ADR:** none — local to the staff page's template

### D15 — The staff page learns a version's key from the answer itself

**Chosen**: each entry in the produced answer gains the version's key, `version_id`. The produced
answer already loads the version, so no query is added, and the copy a person downloads names its
columns and is unchanged.

**Why defensible**: looking the version up again in the admin by document name and number costs a
query and repeats what the answer already knew.

**ADR:** none — one field on one dataclass, recorded in the CHANGELOG

## Producing leaves no trace, and carries no time

From 004.

### Clarification, session 2026-09-21

- **Q**: Is producing an answer itself recorded, the way erasure is? → **A**: No. Reading is not
  changing, and a log of who looked at whose data is more personal data about people who did not ask
  for it. A site needing to evidence that it responded to a request has a process question rather
  than a gap in this package. Raised separately when the specification was approved rather than folded in.

### D4 — Producing an answer leaves no trace

**Ambiguous**: erasure in issue #22 is audited, so producing could be read as needing the same. A
site may also want to evidence that it responded to a request within a deadline.

**Chosen**: no. Reading records does not record anything.

**Why defensible**: an audit trail exists to establish that something changed and who changed it,
and producing an answer changes nothing. Against the case for it, a log of who looked at whose data
is itself personal data about people who did not ask for it, retained indefinitely, which is
exactly what Article XIV is pointed at. A site that needs to evidence its response to a request
needs a record of the request and the response, which is a process it runs rather than a gap in
this package.

Raised with the maintainer when the specification was approved, as a possible separate feature rather than folded in here, because
an access log over consent data is a real want and is not this feature.

**ADR:** none — settled when the specification was approved; the half a future reader would relitigate is in ADR 0013.

### D11 — The answer carries no time of its own

**Ambiguous**: a printed answer handed to somebody normally says when it was produced, and FR-006
requires two productions with no change to the records to say the same thing.

**Chosen**: no produced-at stamp, anywhere.

**Why defensible**: a clock reading on the page makes FR-006 false by construction, and FR-006 is
the requirement that lets anybody trust the answer at all — an answer that differs between two
readings cannot be evidence of anything. Whoever hands an answer over knows when they produced it,
and a site that needs that recorded needs a record of the request and its response, which D4
already established is a process it runs rather than a gap in this package.

**ADR:** docs/adr/0013-an-answer-carries-no-time-of-its-own.md

## What the answer covers

From 004.

### Clarification, session 2026-09-21

- **Q**: Can a host project attach its own data to the answer? → **A**: Not here (FR-018). That is
  R11, aspirational, and the constitution is explicit that a partial answer presented as a complete
  one is worse than no answer. This feature answers for what the package holds and says so.

### D5 — No hooks for the host project's own data

**Ambiguous**: the README and Article XIII both mention exposing hooks so a project can join its own
data to the view a person has of their consent, which could be read as belonging here.

**Chosen**: not here. The answer covers what this package holds, and says so.

**Why defensible**: the hooks are R11, aspirational, and gated behind v2 for a reason. Building
them now would mean this feature's correctness depends on host projects implementing something
correctly, and a host project that implements it badly produces an answer that looks complete and
is not. Article XIII names that as worse than no answer. The statement of coverage in FR-015 is the
honest version of the same thing at a hundredth of the cost.

**ADR:** none — the specification forbids hooks here; ADR 0012 records what was built instead.

### D15 — The coverage statement's exact wording, and the sweep's two lists

**Ambiguous**: FR-015 fixes what the statement must say and FR-016 fixes what it must not, but
neither fixes its wording, and T054/T055 ask for "the list of names" and "the same claims" without
naming them.

**Chosen**: `PersonalRecord.coverage` returns one sentence pair: "This covers what this package
holds about this person. The project may hold further records about them elsewhere that are not
included here." `FORBIDDEN_REGULATION_NAMES` (GDPR, CCPA, CPRA, HIPAA, PIPEDA, LGPD, "data
protection act", "privacy act", each spelled out too where it has one) and
`FORBIDDEN_COMPLETENESS_CLAIMS` (phrases built around "request in full" and "satisfies … request",
not bare "in full" — see below) live once in `tests/test_admin.py` and are imported into
`tests/test_records.py`'s documentation sweep, so a name only has to be listed once for both sweeps
to catch it.

**Why defensible**: the statement names no regulation, does not say "complete" or "in full", and
does not reassure — it states what the answer covers and stops, per Article XIII and the
conventions note on this story's own wording. Bare "in full" was tried first and rejected: it
false-positives on `docs/disclosure.md`'s own pre-existing "hands it over in full", which describes
wording being shown uncut, not a request being satisfied — a different claim the same three words
make. The narrower phrases keep that sentence green while still catching "satisfies your request in
full" if it appeared. Sharing the two lists between the catalog sweep and the documentation sweep
was the deciding point for keeping FR-016 and SC-007 enforced by one list rather than two lists
drifting apart, the same reasoning T049a/T049b already applied to the catalog itself.

**Revisit if**: a real string needs "in full" in a context this sweep would wrongly catch, at which
point the phrase list needs a narrower entry rather than dropping the check.

**ADR:** none — the wording of one string, reviewed where it is defined.

### Scope raised and left out

**An access log over consent data.** Whether a site can see who produced whose records, and when.
It came out of the question in D4, it is a genuine want for a site that has to demonstrate how it
handles requests, and it is covered by no roadmap item. Raised with the maintainer separately rather than
widened into this feature, which answers requests rather than governing who may ask.

## Testing it

From 004.

### D14 — Two pre-existing test modules were extended, and the check for changed tests flagged them

**Ambiguous**: the check for changed tests flags any change to a test file that existed before the
story began, and US-3 changed `tests/test_admin.py` and `tests/test_records.py`.

**Chosen**: approved. Both changes are additions.

**Why defensible**: the whole diff of both files across that range is new classes, new methods, and
one import line each. No assertion in either file was weakened, relaxed, skipped or deleted —
checked by reading every removed line in the range, of which there are two, both imports. Section 4 of the testing standard
ties one source module to one test module, so a story that adds a route to the admin has nowhere
else to put its tests, and the alternative — a test module per story — is the thing that article
exists to prevent.

**Revisit if**: a flag ever covers a removed or altered assertion rather than an addition, which is
a different finding and not one to approve here.

**ADR:** none — a record of how a flagged test change was judged rather than a decision anything inherits.

## Where the code differs

Checked against the code on the worktree. Each entry names the carried text and says what the code does instead.

### Where the page lives, and on which model

- **The package now serves addresses of its own** (004's research R1 and D7, "This package registers no URLconf", "contradict a test on main"). `mvp_compliance/urls.py` exists and a project mounts it for the document pages and the account area's pages (FS-004, FS-008, FS-009, FS-012, FS-013); the test R1 cites is gone, and `tests/test_app.py::test_it_offers_public_urls_for_a_project_to_mount` checks the addresses exist. None of those addresses produces this answer: the admin page is still the only route, as ADR 0011 says, and `Acceptance` is still not registered in the admin (`tests/test_app.py::test_the_disclosure_proxy_is_registered_and_acceptance_is_not`).
- **Four permissions that grant nothing sit beside the one that matters** (004's R2, "They are unavoidable and they grant nothing"). Django still creates `add_disclosure`, `change_disclosure`, `delete_disclosure` and `view_disclosure`, and they grant nothing, as R2 says (`tests/test_admin.py::TestDisclosureRefusals::test_staff_holding_every_other_permission_is_refused`). Setting `default_permissions = ()` on `Disclosure.Meta` would remove them: issue https://github.com/django-mvp/django-mvp-compliance/issues/201.

### Who may produce it

- **Refusals differ by who is refused, not by whom they name** (004's D2 and FR-013; ADR 0011, "a refusal for somebody with records and a refusal for somebody without them are the same response"). `admin_site.admin_view` sends a visitor who is not signed in, or who is not staff, to the admin's sign-in page, and `DisclosureAdmin.changelist_view()` answers "forbidden" to staff without `produce_disclosure`. For each of those, the response is the same whether or not the named person has records (`tests/test_admin.py::TestDisclosureRefusals::test_a_refusal_reveals_nothing`). `docs/disclosure.md` says a refusal "looks the same whichever way it happens", which is wider than this: issue https://github.com/django-mvp/django-mvp-compliance/issues/201.

### Where the page is, and its one route

- **The identifier is in the address** (004's D8, "the identifier appears in the request line a server logs, as every admin object address already does"). The form is a `GET` (`produce.html`), so an email address or login name typed into it is in the URL. Whether the page should stay a `GET` is a question in issue https://github.com/django-mvp/django-mvp-compliance/issues/201.

### Naming a person

- **A wrong or ambiguous name reads as "nothing is held"** (004's D10, "the answer reports the subject it was produced for, and a reader can see which reading was taken"). `resolve_subject()` in `mvp_compliance/records.py` falls through to the text itself when nothing matches, when an email matches more than one account, or when a login name differs only by case, and the page shows only the identifier ("Produced for" in `produce.html`). Issue https://github.com/django-mvp/django-mvp-compliance/issues/201 proposes saying how the text was read.

### What the answer carries

- **The wording is folded on the page** (004's D3, "in full"; D8, "A page already carries the wording in full and can be printed"). Each acceptance's wording sits in a closed `<details>` element under its line (`acceptances.html`), still all on the page. Printing shows only the labels, and the moment of acceptance is shown without seconds or time zone (`accepted_at|date:"DATETIME_FORMAT"`): issue https://github.com/django-mvp/django-mvp-compliance/issues/201.

### The link to a version, and no comparison

- **Who sees the link** (014's D13, "the link is drawn only when the reader may view versions"). `acceptances.html` tests `perms.mvp_compliance.view_version`. The admin also lets a holder of `change_version` open a version, who sees plain text here: issue https://github.com/django-mvp/django-mvp-compliance/issues/201.
- **`version_id`** (014's D15) is `AcceptanceEntry.version_id` in `mvp_compliance/records.py`; a person's copy of their data (FS-012) builds its agreements section from its own kind, `AgreementsPersonalData` in `mvp_compliance/personal_data.py`, and does not read this field.

### Producing leaves no trace, and carries no time

- **The erasure route 004 refers to was rejected** (004's D4, "erasure in issue #22 is audited"; the edge case of a person produced, erased under #22 and produced again). Issue #22 was closed as rejected: no path in the package erases a person's acceptances on request (ADR 0015). An acceptance is removed only with its account, when `MVP_COMPLIANCE_ACCEPTANCES_SURVIVE_ACCOUNT_REMOVAL` is `False` (FS-007, FS-013), and the answer for that person then says nothing is held (`tests/test_records.py::TestSurvivingRecords::test_the_other_setting_leaves_nothing_to_produce`).

### What the answer covers

- **The two shared lists and the documentation sweep are gone** (004's D15, "`FORBIDDEN_REGULATION_NAMES` ... and `FORBIDDEN_COMPLETENESS_CLAIMS` ... live once in `tests/test_admin.py` and are imported into `tests/test_records.py`'s documentation sweep"). Pull request https://github.com/django-mvp/django-mvp-compliance/pull/68 removed both lists and the sweeps that used them when it adopted the testing standard (`docs/contributing/standards/testing.md`, "Fixed wording is never asserted"). The statement of coverage is still the sentence pair D15 chose (`PersonalRecord.coverage`), and it is asserted on a full and an empty answer (`tests/test_records.py::TestCoverage::test_a_full_and_an_empty_answer_carry_the_same_statement`, `tests/test_admin.py::TestDisclosurePage::test_the_page_states_what_it_covers`). The package's sweep of page strings for a claim of compliance (`tests/test_views.py::TestPageStrings`) reads the templates under `templates/mvp_compliance/` and not the two admin templates of this page.
- **Whether the statement should say "consent"** (005's D4 and ADR 0017 read "what this package holds about this person" as a statement about consent). The sentence is unchanged; issue https://github.com/django-mvp/django-mvp-compliance/issues/201 asks whether it and the admin label should say "consent" outright.

### Testing it

- **Untested branches** of `resolve_subject()`: a user model with no `email` field (issue https://github.com/django-mvp/django-mvp-compliance/issues/234) and an email matching more than one account (issue https://github.com/django-mvp/django-mvp-compliance/issues/201).
