# FS-012 decisions

Built from:

- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/012-copy-of-own-data/decisions.md (the opening, D1, D2, D5, D12 and D14, which FS-011 also carries; D3, D4, D6, D9, D11 and D13. D7, D8 and D10 are in FS-011)
- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/012-copy-of-own-data/spec.md (its Clarifications, session 2026-10-21, every question and answer: whether the page exists for a project that has declared nothing, and whether this replaces ADR 0012, which FS-011 also carries; the other five)

Each section below keeps its own numbers. A D-number, an N-number, and an FR-, SC- or US-number, belongs to the old specification named in its section's "From" line: 012 (a person downloads a copy of their data), now FS-011 for declaring what the project holds about a person and FS-012 for the page and the copy. N1 to N3 name the maintainer's planning notes for that specification, kept in [planning-notes.md](planning-notes.md) where they bear on this one. A T-number names a task in that specification's task list. Where the text names an old specification in its "FS-0NN" form and means a subject the package has now, it carries the new number of the specification that holds that subject; where it means the old specification itself, the prefix is dropped. An R-number ("R11") is an item of `docs/ROADMAP.md`. An "Article" is an article of `CONSTITUTION.md`. A file the text names beside it (`spec.md`, `plan.md`, `tasks.md`, `sketch.md`) belonged to the old specification's own folder; the sketch is the working mock-up of the pages that was approved before anything was planned. Issue numbers are this repository's: #47 is the issue 012 was written for, #48 the issue for deleting an account (FS-013), and #116 the open issue on preparing a copy in the background. File and line references point at the code as it stood when each section was written; what the code does now is in "Where the code differs" at the end of this file.

## How these decisions were taken

From 012.

Ambiguities resolved while the spec was written, with the reasons. The short form of each is in
the spec's Clarifications.

## Whether the page exists

From 012.

### Clarification, session 2026-10-21

- **Q**: Does the page exist for a project that has declared nothing? → **A**: No (FR-016). A copy
  holding only the package's own section would look like everything the site holds. Declaring is
  the project saying what the copy covers, and an empty declaration is the project saying it holds
  nothing more. Same approach as the site-wide agreement check, which is off until a project lists
  it.

### D1 — The page needs a declaration to exist

A project that installs the package and mounts its pages, but has said nothing about its own data,
gets no page. Without a declaration, the only thing a copy could hold is the person's acceptances,
and a download offered as "a copy of your data" that holds only those reads as everything the site
holds. Making the page depend on the declaration turns the decision into the project's, which is
where Article XIII puts it. An empty declaration is allowed, so a project that really does hold
nothing else about a person can still offer the page.

**ADR:** docs/adr/0027-a-persons-copy-of-their-data-is-built-from-kinds-the-project-declares.md

### D9 — The stub page view is removed until the view is built

**Decision:** `PersonalDataView` and the `data/` route were removed after T001 rather than kept as a
stub. The three templates and the menu entry stay; the menu drops the entry while no route exists.

**Why:** the documentation check counts a new public view that no page documents, and the stub answered on
every project whether or not it declared anything, which Article XV forbids. T008 builds the view
and the conditional route.

**Revisit if:** T008 is dropped from the plan.

**ADR:** none — a step during the build, with no lasting effect.

## The person's copy and the staff page

From 012.

### Clarification, session 2026-10-21

- **Q**: Does this replace the rule that nothing outside the package can add to the answer about a
  person (ADR 0012)? → **A**: For the person's own copy, yes. ADR 0012 was written for the staff
  page, which answers for consent only, and that page is unchanged. The person's copy is the place
  R11 and Article XIII expect a project's data to be reached "through a documented hook the
  project implements". US-1's rule that a copy is complete or not given is what keeps a badly implemented hook from producing a copy that
  looks complete and is not, the risk ADR 0012 was guarding against. A new ADR records this.

### D2 — ADR 0012 stays for the staff page and is superseded for the person's copy

ADR 0012 forbade anything outside the package from adding to the answer about a person, because a
project that implemented an extension badly would produce an answer that looked complete and was
not. The person's copy cannot avoid that risk: reaching a project's data through a hook the
project implements is what R11 and Article XIII ask for. The risk is handled instead by refusing to
hand over a copy if any part of it fails (US-1), and by naming every kind the copy holds without
claiming it is everything (US-1). The staff page keeps ADR 0012 unchanged. A new ADR records the
split.

**ADR:** docs/adr/0027-a-persons-copy-of-their-data-is-built-from-kinds-the-project-declares.md

## What the copy holds

From 012.

### Clarification, session 2026-10-21

- **Q**: Does the person choose a period or a format? → **A**: No. A copy is everything the
  project declares, and it comes in both a readable and a machine-readable form, so there is
  nothing to choose. A period filter would also make every project's code filter by date, and a
  copy cut to a period looks complete when it is not. Agreed with the maintainer before the spec.

### D14 — data.json holds stored values, the readable page their labels

**Decision:** a choice is written to `data.json` as its stored value and a relation as the related
row's key. `index.html` shows the choice's label and the related row's text. Both are carried in a
`Shown(value, text)`. The test that both parts hold the same records now compares the plain text
fields, because a choice is deliberately written differently in each.

**Why:** The maintainer's ruling when the pull request was reviewed, 2026-10-23. A label is translated, so a copy made in
German and one made in English held different data, and software could not match a label back to
what the project stores.

**ADR:** none — the shape of the data file, documented in the how-to.

## When it was made

From 012.

### Clarification, session 2026-10-21

- **Q**: Is a copy timestamped, given ADR 0013 says an answer carries no time of its own? → **A**:
  Yes (FR-007). ADR 0013 is about the staff answer being evidence that reads the same twice. A
  person's copy is their own file, and they need to tell two copies apart. The package's own
  section inside it still carries only the times stored on the records.

### D3 — The copy carries the time it was made

ADR 0013 keeps the staff answer free of a production time so that two readings of the same records
are equal. A person's copy is not evidence handed to somebody else. It is the person's own file, and
somebody who downloads two copies needs to know which is newer. The package's own section inside
the copy still carries only the times stored on the acceptances.

**ADR:** docs/adr/0027-a-persons-copy-of-their-data-is-built-from-kinds-the-project-declares.md

## Confirming who the person is

From 012.

### Clarification, session 2026-10-21

- **Q**: What about an account with no password and no second factor? → **A**: It is treated as
  having confirmed, as allauth treats it on its own sensitive pages (FR-010, SC-004). The maintainer's
  ruling, 2026-10-23, after the design review found the gap. The alternative, refusing such an
  account a copy until it adds a password or a second factor, was put to him and not taken.

### D5 — The page requires django-allauth to confirm identity

The sketch review asked for confirmation as a separate step, the way allauth guards its sensitive
pages. allauth's `reauthentication_required` does exactly that, and a page of the package's own
would be a second password form without allauth's rate limits, second factors or memory of when
a person last confirmed. allauth becomes an optional extra, and a system check reports a declared
copy on a site without it. Detail in research.md, "Confirming identity".

**ADR:** docs/adr/0028-a-person-confirms-who-they-are-with-django-allauth-before-a-copy.md

### D6 — Opening the page asks, not pressing the button

allauth's decorator can let the page be viewed and ask only on the download. It then replays the
download after confirmation, which leaves the person on the confirmation page while the file
arrives. Guarding the whole page makes confirmation the first step and returns them to the page,
which is what allauth's own sensitive pages do. A download pressed after the confirmation has
expired is still replayed from the confirmation page by allauth, which is acceptable.

**ADR:** none — the page's flow, recorded in docs/how-to/declare-what-the-project-holds-about-a-person.md.

### D11 — An account with nothing to confirm with is not asked

**Decision:** an account with no password and no second factor reaches the page and downloads its
copy without being asked to confirm, because allauth treats it as recently confirmed. The package
adds no stricter rule of its own. The spec's FR-010, SC-004 and the assumption about confirming
are amended to say so.

**Why:** The maintainer's ruling, 2026-10-23, after the design review (SEC-001) found that allauth's
`did_recently_authenticate` returns true for such an account
(`allauth/account/internal/flows/reauthentication.py:76-83`). It matches allauth's own sensitive
pages, such as adding a second factor, and does not lock a person out of their own data.

**ADR:** docs/adr/0028-a-person-confirms-who-they-are-with-django-allauth-before-a-copy.md

## A copy that cannot be made

From 012.

### D12 — A section records the kind that produced it

**Decision:** `PersonalDataSection` has a `kind` field, the dotted path of the declared kind, filled in by `PersonalDataCopy.collect`. The copy uses it to name the kind when a file cannot be opened or the kind's own template raises while the copy is written.

**Why:** the plan names the kind's path in every failure, but a section alone does not say which kind made it. Carrying the path with the section avoids a second mapping beside it.

**Revisit if:** sections are built anywhere other than `collect`, in which case the field is empty and the failure names no kind.

**ADR:** none — a field on an internal structure.

## Recording, limits, and preparing a copy in the background

From 012.

### Clarifications, session 2026-10-21

- **Q**: Is making a copy recorded? → **A**: Not by the package (FR-008, FR-025), consistent with
  FS-010: a log of reads is more personal data. The project is told and decides what to keep.

- **Q**: Built while the person waits, or in the background? → **A**: While they wait, here.
  Background preparation, and the setting that chooses between them, is #116. The way a project
  declares its kinds does not depend on a request, so switching later needs no change to a
  project's declarations.

### D4 — No limit on how often a person can ask

Each request builds a copy afresh and keeps nothing. A limit would need the package to store when a
person last asked, which is personal data it otherwise has no reason to keep, and a project that
needs one has throttling of its own. Moving the work off the web request is #116.

**ADR:** none — nothing is built for it, and the reason is in the spec's scope.

## Telling the project

From 012.

### D13 — US-3 was built directly, not handed on

**Decision:** the two tasks of US-3, the signal and its three tests, were written
directly rather than handed to someone else to build.

**Why:** one signal declaration and one `send_robust` call in a view that already exists, with no
design content. Handing it on would have cost more than the work.

**ADR:** none — how the work was done, not a decision about the package.

## Where the code differs

Checked against the code on the worktree. Each entry names the carried text and says what the code does instead.

### Whether the page exists

- **The menu entry carries its own condition** (012's research, "Whether the page exists": "The menu entry needs nothing: an entry whose address does not resolve is dropped (ADR 0020)"). The "Your data" entry in `mvp_compliance/menus.py` is offered under `check=lambda request, **kwargs: personal_data_declared()`, so the menu never tries to reach the page on a project that has not declared anything and logs nothing about it. It sits under the account area's "Privacy" heading beside "Agreements" and "Delete account" (FS-009, FS-013).
- **The stub view** (012's D9, "removed until T008"). `PersonalDataView` is built, and `mvp_compliance/urls.py` adds `data/` (the name `personal-data`) only while `personal_data_declared()` is true. The page also answers "not found" while `account-center` does not reverse or `allauth.account` is not installed (`PersonalDataView.dispatch`). The slug `data` is reserved so no document takes the address (FS-001).
- **The page heading and the kinds** (012's research, "What the sketch needs and faked, answered", first row: "The page instantiates the classes and reads them"). The page lists no kinds and reads no class when it is opened; `personal_data.html` says what the download is. The kinds are read only when a copy is made.

### Making the copy

- **What fails as a kind** (012's research, "Building the copy": "Any exception from a kind or from opening a file is logged"). `PersonalDataCopy.guard()` also covers a kind's own template (`get_section`) and the encoding of each section's data (`get_json`), so a value JSON cannot hold fails as its kind. Several mistakes still get past the guard and end on the generic error page: rows that do not match their columns, a `collect` that returns something other than a section, a kind that cannot be instantiated, a missing stylesheet, and every copy on a site with `USE_TZ = False`: issue https://github.com/django-mvp/django-mvp-compliance/issues/213.
- **The package's own section** (012's research, "Building the copy": it "reads `records.produce()`"). `AgreementsPersonalData.collect()` takes the one section of `records.produce(Acceptance.subject_of(user))` by position, and leaves out the IP address an acceptance may carry: issue https://github.com/django-mvp/django-mvp-compliance/issues/215. It is left out of the copy, and of the keys the signal carries, when the person has agreed to nothing (`PersonalDataCopy.collect`).
- **The download's name** (not in the old text). `PersonalDataView.post()` names the file `copy-of-your-data-<date>.zip`, from the day the copy was made.
- **How many times the data is encoded** (012's research, "Building the copy": `json.dumps(…, cls=DjangoJSONEncoder)`). `get_json()` encodes each section once to check it under its kind's guard and again to write it. A kind listing a foreign key runs one query per record: issue https://github.com/django-mvp/django-mvp-compliance/issues/217.

### Confirming who the person is

- **No `csrf_protect` and no `no-store` on the copy page** (012's D5 and D6 describe the guard on `get` and `post`). `PersonalDataView` carries `reauthentication_required` on both, as decided, but, unlike `AgreementView` and `DeleteAccountView`, not `csrf_protect`, and the download is not marked `no-store`: issue https://github.com/django-mvp/django-mvp-compliance/issues/217.
- **A person stopped by the agreement check** cannot reach allauth's confirmation page, so cannot reach the copy without agreeing first: issue https://github.com/django-mvp/django-mvp-compliance/issues/197.

### Telling the project

- **When `personal_data_copied` is sent** (012's research, "What the sketch needs and faked, answered": sent with `send_robust` "as `version_published` already is"). `PersonalDataView.post()` sends it once the file is written and before the response is streamed, so "handed over" means the download has started: issue https://github.com/django-mvp/django-mvp-compliance/issues/215. A receiver that raises is logged at ERROR and the download goes ahead.

### Wording

- **The page's lead claims more than the copy holds** ("Download a copy of what this site holds about you, as a single file.", `PersonalDataView.page_lead`), and the page promises "the files you uploaded" on every site: issue https://github.com/django-mvp/django-mvp-compliance/issues/215.
