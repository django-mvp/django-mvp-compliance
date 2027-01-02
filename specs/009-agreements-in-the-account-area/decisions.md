# FS-009 decisions

Built from:

- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/008-agreed-documents-in-account-area/decisions.md (the opening and D2, which FS-004 also carries; D3, which FS-001 also carries; D4 to D9. D1, the document page's layout, is in FS-004)
- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/008-agreed-documents-in-account-area/spec.md (its Clarifications, session 2026-10-01, every question and answer)
- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/014-comparing-versions/decisions.md (the opening, D7, D10 and D12, which FS-005 also carries, and D6, which FS-008 also carries)
- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/014-comparing-versions/spec.md (its Clarifications: from session 2026-10-26, which accepted version is compared, which FS-008 also carries; from session 2026-10-27, how detailed the wording of a link is, which FS-005 and FS-008 also carry)

Each section below keeps its own numbers. A D-number, and an FR-, SC- or US-number, belongs to the old specification named in its section's "From" line: 008 (what a person has agreed to, in their account area), now FS-009 apart from the reserved slug (FS-001) and the document list moved into a column of its own (FS-004); 014 (comparing two versions of a document), now FS-005 apart from the offers on the agree page (FS-008), in the account area (FS-009, its share here) and on the staff page (FS-010). Two sections may carry the same D-number when they come from different old specifications; the "From" line above them says which. A T-number names a task in that specification's task list. Where the text names an old specification in its "FS-0NN" form and means a subject the package has now, it carries the new number of the specification that holds that subject; where it means the old specification itself, the prefix is dropped. An R-number ("R4", "R9") is an item of `docs/ROADMAP.md`. An "Article" is an article of `CONSTITUTION.md`. A file the text names beside it (`spec.md`, `plan.md`, `tasks.md`, `sketch.md`) belonged to the old specification's own folder. Issue and pull request numbers are this repository's: #66 is the issue 008 was written for, #133 the issue 014 was written for, #132 the issue for the summary of what changed, and #71 the open issue on the design of the document page. File and line references point at the code as it stood when each section was written; what the code does now is in "Where the code differs" at the end of this file.

## How these decisions were taken

From 008.

Rationale too long to sit inside `spec.md`, and the record of every ambiguity resolved without
escalating it. Each entry names what was unclear, what was chosen, and why the choice is
defensible. The rulings made while specifying are in `spec.md` under *Clarifications*, and what was
settled by eye on the prototype is in `sketch.md`.

From 014.

Rationale too long to sit inside `spec.md`, and the record of every ambiguity resolved without
escalating it. The feature request (#133) was read and specified without a round of questions, so
each place it was silent was filled with a reading and is listed here. Each entry names what was
unclear, what was chosen, and why the choice is defensible. Any of them can be overruled in review
of the specification.

## What the list shows

From 008.

### Clarifications, session 2026-10-01

- **Q**: Is the list one line per acceptance, or one entry per document? → **A**: One entry per
  document with the accepted versions under it (FR-001, FR-002). The question a person brings is
  "what did I agree to about the terms", and whether a newer version is in force is a fact about
  the document, not about one acceptance. A flat log would repeat that statement on every line or
  leave the reader to work out which line it belongs to.
- **Q**: Does a document appear when the person accepted a version of it and it has since been
  made a notice? → **A**: No (FR-006). FS-001 settled that a notice's page stops saying the reader
  agreed, because a page describes the document as it now stands. The list follows the same rule.
  The acceptance is untouched, is still produced by the FS-010 page, and the document returns to
  the list if its kind is changed back.
- **Q**: In what order are documents and versions listed? → **A**: Versions by publication, newest
  first (FR-002), so the version nearest to what is in force is read first. Documents follow the
  order the package already lists documents in on a document page, so a person meets them in the
  same order in both places.

### D5 — Three versions shown before the fold

**Ambiguous**: FR-019 fixes three shown and a fold above four. Whether the number should be a
setting was open.

**Chosen**: a class attribute on the view, `shown_first = 3`. No setting.

**Why defensible**: the number was settled on the prototype. A project that wants another
subclasses the view and mounts its own route, which needs no new public setting to maintain.

**Revisit if**: a project asks for it.

**ADR:** none — one attribute on one view, documented in `docs/pages.md`.

## A newer version in force, and the comparison it offers

From 014.

### Clarification, session 2026-10-26

- **Q**: When a person accepted several versions of a document, which one is compared with the
  version in force? → **A**: The newest one they accepted (FR-015, FR-016). It is the last wording
  they agreed to, so its comparison with the version in force is exactly what they have not agreed
  to.

### Clarification, session 2026-10-27 (review of the prototype)

- **Q**: How detailed is the wording of a link to a comparison? → **A**: Generic, the same wherever
  it appears. The versions it compares are shown on the comparison itself.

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

### D12 — Links to a comparison are worded the same everywhere

**Chosen**: every link that opens a comparison uses one short, generic wording, with no version
numbers in it. Ruled by the maintainer on reviewing the prototype ("far too detailed").

**Why defensible**: the comparison itself names both versions, so the link needs to say only where
it leads.

**ADR:** none — a wording ruling local to four templates

## What a project mounts

From 008.

### Clarification, session 2026-10-01

- **Q**: What does a project have to mount for the page to exist? → **A**: The account area and the
  package's own pages (FR-012). Every listed version links to a page the package serves, so a
  list in a project that serves none of those pages would be a list of dead links. With either
  missing, the entry and the page are absent and nothing else changes (FR-013).

### D4 — A project without the account area gets "not found", decided by whether the area's address resolves

**Ambiguous**: FR-013 wants the page absent when the account area is not mounted. django-mvp has no
setting that says whether it is.

**Chosen**: the view answers 404 when the name `account-center` does not reverse.

**Why defensible**: mounting `mvp.urls` is the only switch django-mvp has for the area, and the
shell's own links to it are conditional on the same reverse. A URLconf cannot make the decision at
import time, because reversing while URLconfs are still loading is circular.

**Revisit if**: django-mvp publishes a way to ask whether the area is mounted.

**ADR:** docs/adr/0020-the-package-adds-to-the-account-areas-menu-and-to-none-of-the-projects.md

## The address

From 008.

### D3 — The list's address is `agreed/`, and the slug is refused by a field validator

**Ambiguous**: FR-014 asks that no document may take the list's address, without naming the address
or where the refusal lives.

**Chosen**: `agreed/` beside the document pages, listed ahead of the slug route.
`Document.RESERVED_SLUGS` holds the segment, and a validator on `Document.slug` refuses it with the
code `reserved`.

**Why defensible**: a slug is already validated by a field validator, so the admin refuses a
reserved slug in the same place and the same way as an upper-case one. Route order alone guarantees
the address never answers with a document, including for a document created from code.

**Revisit if**: the package gains more fixed addresses beside the document pages. A prefix that no
slug can match would then be cheaper than a growing reserved set.

**ADR:** none — local to one field and one route; the reserved slug is documented in `docs/models.md`.

## Menus

From 008.

### D2 — The 006 menu test is narrowed, not removed

**Ambiguous**: `TestNoMenuEntry.test_the_package_does_not_touch_the_menu_library` refuses any
mention of the menu library in the package. FR-011 requires a menu entry in the account area.

**Chosen**: the test asserts that no module in the package names `AppMenu` or `MobileFooterMenu`, the
two menus django-mvp gives a project. Its sibling, which
checks the project's menu is unchanged after serving every page, stays as it is.

**Why defensible**: 006's FR-014 reads "the package MUST NOT add anything to the host project's
menus or navigation". The account area's menu belongs to django-mvp and exists for installed
packages to add to. The original assertion was wider than its requirement, and the narrowed one
still fails if the package ever touches the project's own menu.

**Revisit if**: a later feature wants an entry in the project's own menu, which FS-004 forbids.

**ADR:** docs/adr/0020-the-package-adds-to-the-account-areas-menu-and-to-none-of-the-projects.md

## Reading one's own list writes nothing

From 008.

### Clarification, session 2026-10-01

- **Q**: Does a person reading their own list count as their records being produced, which FS-010
  records each time? → **A**: No (FR-016). That record exists so a site can say who looked at whose
  records. A person reading their own is not that, and writing a row on every page view would add
  personal data about ordinary browsing.

## The specifications of the pages that gained a comparison

From 014.

### D10 — The specs of the pages that gain an offer are edited when this is built

**Ambiguous**: 008 says its list "offers no way to accept" a newer version, and 009 says a
summary of what changed "is R6". Neither mentions comparisons.

**Chosen**: this spec states what each of those pages offers. When the feature is built, the scope
lines of 004, 006, 008 and 009 that describe what their pages show are brought up to
date in the same pull request, so each still reads as current. #132 is editing 002 and 009 at
the same time, and the later of the two to merge reconciles 009.

**ADR:** none — a documentation task carried out in this pull request

## Building and testing it

From 008.

### D7 — The groundwork was done directly, before the first story was built

T001 and T002 remove code and edit two test helpers, the catalog and two documents. There is no
design in them and nothing to build, so they were done in place and checked with the full suite
before the first story was started.

**ADR:** none — how this run was carried out; nothing in the code depends on it.

### D8 — The projects that leave part out are tested with `pytest.mark.urls`

**Decision:** `TestWithoutTheAccountArea` and `TestWithoutThePackagePages` select their URLconf with
`@pytest.mark.urls("tests.urls_package_only")` and `@pytest.mark.urls("tests.urls_mvp_only")`, not
`@override_settings(ROOT_URLCONF=...)`.

**Why:** the suite's tests are plain classes, and Django refuses to decorate anything but a
`SimpleTestCase` subclass with `override_settings`. `tests/test_admin.py` already selects its URLconf
the same way. The marker also clears the URL caches around each test, so no resolver outlives it.

**Revisit if:** the suite moves to `TestCase` classes.

**ADR:** none — a test-suite detail that follows what `tests/test_admin.py` already does.

## Design review and code review

From 008.

### D6 — What the design review found, and what was done

The design review read the plan against the specification, the constitution and the resolved packages.
No finding against the specification, and none on security.

- **The string tests cannot read a plural (high).** The list's template holds the package's first
  `{% plural %}` block, and the two helpers behind the catalog tests would have reported it missing
  however the catalog was generated. T001 now teaches both helpers to read a plural. No assertion is
  loosened.
- **The catalog was regenerated a task too late (medium).** A task that adds a string now
  regenerates the catalog itself, so the suite is green at each task and not only at the story's
  last one.
- **Documentation still said the package adds nothing to menus (low).** T009 corrects those lines.
- **The narrowed menu test left the mobile dock unguarded (low).** It now names both of the
  project's menus (D2).
- **A test walking the URLconf for fixed routes was speculative (low).** Dropped. There is one fixed
  route, and both halves of FR-014 are tested without it (D3).
- **The admin case of the reserved slug sat in the models test module (low).** Moved to
  `tests/test_admin.py`.

Carried to the build as things to watch: the "not found" check comes before `super().dispatch()`
(T013), and a person with no acceptances costs one query fewer than a person with any, which
SC-005 does not compare.

`CONTEXT.md` lists *agreement* among the words to avoid for an acceptance. The menu entry's label,
"Agreements", was chosen in review of the prototype and is kept as approved wording. It is a label a
person reads, not a name in the code.

**ADR:** none — a record of review findings, not a decision that constrains later work.

### D9 — What the code review found, and what was done

The code review read the whole branch for correctness, against the specification, and for security.
Verdict: approve. No critical, high or medium finding, and nothing on access to a person's records.

- **The documentation named the wrong template blocks (low).** `docs/pages.md` said the document
  page fills `page.content` and `page.actions`. It now fills `styles` and `page.content-wrapper`,
  so a project template that extends the package's and overrides the old blocks is silently
  ignored. The page and the changelog now say so.
- **The rendered list was not swept for a claim of compliance (low).** The existing sweep reads the
  templates' strings and the document pages. A new test opens the list signed in and checks the
  whole page, which covers its title, trail and menu entry. It was confirmed to fail when a
  forbidden word is put in the subtitle.

Both were small enough to fix in place. Also corrected from the review's notes: a broken table in
`docs/pages.md`, two sentences that predated the list, the mention of `LOGIN_URL`, and a changelog
line about running `collectstatic` after the upgrade.

Left as it is: the singular form of the folded-versions count can never be shown, since a fold
always holds at least two. The plural block stays because the number is a class attribute a project
may change, and the approved template is not edited for it.

**ADR:** none — a record of review findings, not a decision that constrains later work.

## Where the code differs

Checked against the code on the worktree. Each entry names the carried text and says what the code does instead.

### The address

- **More fixed routes, and five reserved slugs** (008's research, "The package's URLconf has one route"; D3, "`Document.RESERVED_SLUGS` holds the segment"). `mvp_compliance/urls.py` now lists `agree/`, `agreed/` and `deleted/` ahead of the slug route, adds `data/` and `delete/` under conditions (FS-012, FS-013), and serves `<slug>/compare/` (FS-005) before `<slug>/`. `Document.RESERVED_SLUGS` in `mvp_compliance/models.py` holds `agreed`, `agree`, `data`, `delete` and `deleted`, and the validator still refuses each with the code `reserved` (FS-001). The revisit condition D3 names, more fixed addresses beside the document pages, has been met; the reserved set grew rather than a prefix being introduced.

### Inside the account area, and its menu

- **One heading holding the package's entries, not one entry** (008's research, "The menu entry: `AccountCenterMenu` ... appending to it is safe"). `mvp_compliance/menus.py` appends one `MenuGroup` named `privacy`, labelled "Privacy", holding "Agreements", "Your data" and "Delete account". A heading with no visible entries is not drawn (`tests/test_menus.py::TestPrivacyHeadingWithoutThePackagePages`), and the two conditional entries carry the conditions their pages are mounted under as their checks (`tests/test_menus.py::TestEntriesFollowWhatIsMounted`). ADR 0020 says so.
- **The narrowed menu test** (008's D2) is `tests/test_views.py::TestNoMenuEntry::test_the_package_does_not_touch_the_menu_library`, which refuses any mention of `AppMenu` or `MobileFooterMenu`, as D2 chose.

### The queries

- **Where the first query lives** (008's research, "`Acceptance.objects.for_person(user)`, `models.py:814`, narrowed by `Document.Kind.AGREED`"). The narrowing and ordering are `AcceptanceQuerySet.of_agreed_documents()` in `mvp_compliance/models.py`: documents people agree to, `select_related("version__document")`, ordered by the document's name and then newest published first. `AgreedDocumentsView.get_entries()` calls it on `Acceptance.objects.for_person(request.user)`. The second query is `Version.objects.current().filter(document__in=...)`, which Django answers without a query when the person has no acceptances, as 008's D6 noted.

### Reading one's own list writes nothing

- **The staff page records nothing either** (008's clarification, "which FS-010 records each time"). The question's premise does not hold for the code: `mvp_compliance.records.produce()` and `DisclosureAdmin.changelist_view()` write nothing, and producing an answer leaves no trace (004's D4, ADR 0013, FS-010). The answer, that reading one's own list writes nothing, is what `AgreedDocumentsView` does (`tests/test_views.py::TestAgreedDocuments::test_opening_the_page_writes_nothing`).

### The specifications of the pages that gained a comparison

- **The old specifications are replaced** (014's D10, "the scope lines of 004, 006, 008 and 009 ... are brought up to date"). The pages that gained an offer are now described by FS-004, FS-008, FS-009 and FS-010, and each states the offer its page makes, or for FS-010 that it makes none.

### Design review and code review

- **The document page's template blocks** (008's D9, "It now fills `styles` and `page.content-wrapper`"). The document page has since been rebuilt: `document_detail.html` fills `page.side`, `page.actions` and `page.content` (FS-004).
- **The singular form of the folded count** (008's D9) still cannot be shown with `shown_first = 3`, since a fold holds at least two; the `{% plural %}` block in `agreed_documents.html` is kept for a subclass that changes the number.

### Open issues bearing on this page

- The page's `<title>` carries no page name, the alert about a newer version is announced as an alert although it is part of the page as served, and its two buttons do not name their document: issue https://github.com/django-mvp/django-mvp-compliance/issues/206.
- The "not found" guard and the breadcrumbs of `AgreedDocumentsView.dispatch()` and `get_breadcrumbs()` are copied in `PersonalDataView` and `DeleteAccountView`: issue https://github.com/django-mvp/django-mvp-compliance/issues/231.
- An account created with a removed account's primary key sees the removed account's acceptances on this page: issue https://github.com/django-mvp/django-mvp-compliance/issues/203.
