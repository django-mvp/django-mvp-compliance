# FS-004 decisions

Built from:

- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/006-documents-readable-as-pages/decisions.md (the opening, D1, which FS-001 also carries, and D3 to D9; D2, the existing tests gaining a slug, is in FS-001)
- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/006-documents-readable-as-pages/spec.md (its Clarifications, session 2026-09-26: every question and answer except whether upgrading gives existing documents a slug, which is in FS-001; the question whether a slug can change is in FS-001 too)
- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/008-agreed-documents-in-account-area/decisions.md (the opening, D1, the document page's layout, and D2, the menu test, which FS-009 also carries; every other entry is in FS-009, and D3 in FS-001 as well)

Each section below keeps its own numbers. A D-number, and an FR-, SC- or US-number, belongs to the old specification named in its section's "From" line; a T-number names a task in that specification's task list, and a code such as SPEC-001 names a finding of the design review recorded in that specification. The old specifications are named by their numbers: 006 (documents and their versions readable as pages of the site), now FS-004 apart from its slug rules (FS-001), its slug in the admin (FS-002) and its template overrides (FS-014), and the share taken from 008 (what a person has agreed to, in their account area: the document list moved into a column of its own, and the menu test), whose other material is in FS-009 and FS-001. Where the text names an old specification in its "FS-0NN" form and means a subject the package has now, it carries the new number of the specification that holds that subject; where it means the old specification itself, the prefix is dropped. In 006's research, R1 to R4 name its own sections; every other R-number ("R2", "R4", "R7") is an item of `docs/ROADMAP.md`. An "Article" is an article of `CONSTITUTION.md`. A file the text names beside it (`spec.md`, `plan.md`, `tasks.md`, `sketch.md`) belonged to the old specification's own folder. Issue and pull request numbers are this repository's: #58 is the issue 006 was written for, #66 the issue 008 was written for, and #71 the open issue on the design of the document page. File and line references point at the code as it stood when each section was written.

## How these decisions were taken

From 006.

Rationale too long to sit inside `spec.md`, and the record of every ambiguity resolved without
escalating it. Each entry names what was unclear, what was chosen, and why the choice is
defensible.

From 008.

Rationale too long to sit inside `spec.md`, and the record of every ambiguity resolved without
escalating it. Each entry names what was unclear, what was chosen, and why the choice is
defensible. The rulings made while specifying are in `spec.md` under *Clarifications*, and what was
settled by eye on the prototype is in `sketch.md`.

## The address

From 006.

### Clarification, session 2026-09-26

- **Q**: Can a document's slug change? → **A**: Until the document's first version is published,
  yes. After that, never (FR-017). No address exists before publication, so nobody can have linked
  to it, and correcting a typo in the slug costs nothing. After publication the address is the
  whole point, and a changed slug breaks every footer link and every link already sent to someone.

### D1 — A document's address comes from a slug, not its name

**Ambiguous**: the issue asks for an address that keeps working, and a document today has only a
name. The name is the obvious thing to build an address from.

**Chosen**: each document gains a slug, suggested from its name, editable until the document's first
version is published and fixed from then on (FR-015 to FR-017). The name stays editable for ever.

**Why defensible**: names get reworded. "Terms" becomes "Terms of use", and a privacy policy gets
renamed when a site adds a second one for a different audience. An address built from the name
would break every footer link and every link already sent to somebody at exactly that moment, which
is the failure the issue exists to prevent. Freezing at first publication rather than at creation
lets a typo be fixed while it costs nothing, because no address is served until something is
published. This follows the same rule as the rest of the package: what has been published is not
changed.

**ADR:** docs/adr/0019-a-documents-address-is-fixed-once-a-version-is-published.md

### D4 — The package now has public addresses

**Ambiguous**: `tests/test_app.py` held two tests asserting the package ships no `urls` module,
from 002 (its D11) and 004 (T031). This feature exists to add one.

**Chosen**: the two tests are replaced by one asserting the module exists and is namespaced
`mvp_compliance`, citing the specs it supersedes, the same way 002's D11 replaced 001's
assertion.

**Why defensible**: a later approved specification supersedes an earlier one where they conflict.
Both old tests pinned a boundary that was true of the features that wrote them, and 006 moves it
on purpose.

**ADR:** none — the supersession is recorded here and in the test's docstring.

## One page per document, the version chosen by `?version=`

From 006.

### Clarifications, session 2026-09-26

- **Q**: How is an earlier version read, and where are the versions listed? → **A**: On the one
  canonical document page, with `?version=<number>` choosing the version (FR-002). A version
  switcher among the page's actions, on every document page, lists every published version
  (FR-003, FR-011). There is no separate page for a version or for a list of versions.
  Maintainer's ruling at the walkthrough.
- **Q**: Is there a page listing every document? → **A**: No. Every document page carries the list of
  documents beside its wording (FR-004), so a separate page adds nothing. Maintainer's ruling at the
  walkthrough.

### D5 — "versions" is the version list, not a malformed number

**Ambiguous**: US-2's converter test listed `versions` among the segments that must not resolve at
all. US-3 adds the version list at exactly that address.

**Chosen**: `versions` leaves that list, and a separate test asserts it resolves to the `versions`
address. The remaining cases still prove that a malformed number resolves to nothing.

**Why defensible**: the US-2 test was checking that `versions` is never taken for a version number.
That is still true, and the new test states it more precisely.

**ADR:** none — local to this feature's tests.

### D6 — The second walkthrough removes the version list and its tests

**Ambiguous**: T029 authorised rewriting `tests/test_urls.py::test_versions_is_the_version_list_not_a_number`
into a test that `/legal/<slug>/versions/` is `Resolver404`, and deleting `TestVersionListView` and
every other assertion about the list page or the "All versions" menu item — tests this feature's
own earlier tasks (T014, T027) wrote and that were passing.

**Chosen**: removed `TestVersionListView` in full; removed `test_the_menu_ends_with_a_link_to_the_version_list`,
the "All versions" assertions in `TestDocumentView` and `TestPageStrings`, the versions entry in
`TestBreadcrumbTrails` and `TestTemplateOverride`, and the versions case in `TestNoMenuEntry`'s loop.
`tests/test_urls.py::test_versions_is_the_version_list_not_a_number` became
`test_versions_is_still_not_a_number`, asserting `Resolver404` (this reverses D5).

**Why defensible**: the maintainer ruled at the second walkthrough that a separate list page is
overkill now the document page carries a "Previous versions" dropdown (FR-011, spec.md
Clarifications). The deleted tests pinned a page that no longer exists; keeping them would pin dead
code. Every deletion was listed when that story was finished.

**ADR:** none — recorded here and in the task that authorised it.

### D7 — The third walkthrough removes the version page and its tests

**Ambiguous**: T031 authorised deleting or rewriting every pre-existing test that exercised
`VersionView`, the `mvp_compliance:version` URL name or `VersionNumberConverter`, and every
assertion about the old "Previous versions" label or behaviour (no menu on a single-version
document, only earlier versions listed) — tests this feature's own earlier tasks (T011, T027, T030)
wrote and that were passing.

**Chosen**: removed `TestVersionView` and `TestPreviousVersionsMenu` in full; rewrote
`subtitle_addresses`/`version_address` in `tests/test_views.py` to build `?version=` addresses
instead of reversing the removed URL name; rewrote every test that reversed
`mvp_compliance:version` directly (`TestPageSubtitle`'s query-count test, `TestTemplateOverride`'s
no-override test, `TestNoMenuEntry`'s menu sweep, `TestPageStrings`'s compliance-wording sweep and
German-rendering test) to use the document address with `?version=` instead; deleted
`tests/test_urls.py` (it tested only the removed converter). The content those old tests
demonstrated — a superseded version's stored HTML, an earlier version's wording surviving a later
publication, 404 for another document's number, a never-published number and a draft's would-be
number — is ported into new `TestDocumentView` methods addressed by `?version=`.

**Why defensible**: the maintainer ruled at the third walkthrough that there is one canonical page
per document, the version chosen by `?version=`, and no separate page or address for a version
(spec.md Clarifications). The deleted and rewritten tests pinned a URL, view and label that no
longer exist; keeping them unrewritten would leave the suite red for reasons unrelated to any real
regression. Every deletion was listed when that story was finished.

**ADR:** none — recorded here and in the task that authorised it.

### D8 — One page-strings sanity check drops its per-template assertion

**Ambiguous**: `TestPageStrings.test_every_string_in_a_page_template_is_in_the_english_catalog`
asserted `msgids` non-empty for every page template, as well as `msgids <= catalog`. Between T031
(which removes the old "Previous versions" dropdown, `document_detail.html`'s only translatable
content at the time) and T032 (which adds the replaced-version alert), `document_detail.html`
legitimately carries no translatable string for one commit.

**Chosen**: dropped `assert msgids` from the per-template, per-path test (it still asserts
`msgids <= catalog`, which holds vacuously for an empty set and is the only claim SC-008 actually
makes) and added a separate `test_at_least_one_page_carries_a_translatable_string`, asserting the
same sanity property — that the extraction regex is finding real strings somewhere — across all
page templates together rather than each one individually.

**Why defensible**: the per-template non-empty assertion was never a stated requirement (FR-019,
SC-008); it was an incidental strictness that happened to hold while every existing page carried a
menu or a sentence. Nothing in the spec says every page must always carry translatable text. This
change is not one of T031's authorised removals in the strict sense (it does not exercise the
removed view, URL or converter directly), so it is logged here rather than folded silently into D7.

**ADR:** none — recorded here and in the list of what T031 changed.

## Drafts are never shown

From 006.

### Clarification, session 2026-09-26

- **Q**: Do members of staff see drafts on the public pages? → **A**: No (FR-007). The admin already
  previews drafts. A public page that looks different depending on who is signed in makes "what does
  the site say today" harder to answer, and a member of staff could mistake a draft for the version
  in force.

## A superseded version, and the line under the name

From 006.

### Clarifications, session 2026-09-26

- **Q**: What does the notice on a superseded version link to: the version that replaced it, or the version
  in force? → **A**: The document's page (FR-010), which always shows the version in force. After two
  rewordings, the version that directly replaced it is superseded too, and "the next one" would send
  the reader to another old page.
- **Q**: How does a page say which version it is, and where do earlier versions go? → **A**: The
  line under the name reads `v2026.1 - <date>`, with `· Agreed on <date>` added for a
  signed-in visitor who accepted that version (FR-009). Maintainer's ruling at the walkthrough.

## The list of documents beside the wording

From 006.

### Clarification, session 2026-09-26

- **Q**: Does the document list include a document with only drafts? → **A**: No (FR-004). Its page
  answers "not found", so listing it would give the reader a dead link.

### D9 — Two tests narrowed to the element they check

**Ambiguous**: with the document list on every page, the page always links to the document being
shown, and a link follows the version switcher in the markup. Two tests read the whole page: one
asserted the document's own address appears nowhere when no alert is shown, and one counted every
link from the switcher to the end of the page.

**Chosen**: the alert test keeps its assertion that no alert is drawn and drops the page-wide link
check. The switcher test's helper stops at the document list, so it counts the switcher's links only.

**Why defensible**: both tests still prove what their names say. They were only reading beyond the
element they are about, which the new layout made visible.

**ADR:** none — local to this feature's tests.

From 008.

### D1 — The document page's layout changes with this feature

**Ambiguous**: the specification said this feature changes nothing on the document page and left
its design to issue #71. Review of the prototype asked for that page's list of documents to move
into a card in a column of its own, pinned while the document scrolls.

**Chosen**: the layout change ships here. `spec.md` is marked refined, with the scope sentence
struck through and the reason given. No user story was added.

**Why defensible**: the change was asked for by the person who approved the specification, on this
pull request. It alters layout only: what the page shows, who reads it and its addresses are
untouched, and its existing tests pass unchanged. The testing standard gives layout no acceptance
criterion, so there is nothing for a story to carry. The rest of #71 stays open.

**Revisit if**: #71 settles a different layout for the page.

**ADR:** none — a scope ruling for this feature; nothing later inherits it.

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

## Design review

From 006.

### D3 — Design review outcome

One verified high finding (SPEC-001, 006's D2, carried in FS-001) and three low ones. All four were applied as edits
to `tasks.md` and `plan.md`: T001/T002 fix the existing tests and the demo seed in the same task
that adds the slug, T002 adds the manager forwarder, the views section says what each view must
override, and T024 gains the no-compliance-claim assertion. The note that `pyproject.toml` lists
only Django 5.2 and 6.0 was checked and is wrong: 6.1 is listed.

**ADR:** none — a record of this feature's review, not a durable decision.

## Where the code differs

Checked against the code at the source commit. Each item names the material above that no longer matches, what the code does instead, and why where history shows it.

### Rendering inside the django-mvp shell

- **The page fills three of the shell's blocks, not one** (006's R1, "Templates extend `page_view.html`, fill `page.content` only"). `mvp_compliance/templates/mvp_compliance/document_detail.html` still extends `page_view.html`, and fills `page.side` with the list of documents, `page.actions` with the version switcher, the "See what's changed" dropdown and the button that opens the list on a narrow screen, and `page.content` with the replaced-version alert and the wording. `DocumentView.directory` is still `[]`. Why: the list moved into a column of its own (008's D1) and the comparison was added (FS-005).
- **The wording is wrapped in `prose max-w-none`** (006's R2, "The wording is wrapped in `prose`"). The template adds `max-w-none`, so the text fills the main column instead of stopping at the typography plugin's measure. No size or colour modifier is used, as R2 says.

### The address

- **A declared document's slug is fixed from the start** (006's D1, "editable until the document's first version is published"). A document the project declares in `MVP_COMPLIANCE_DOCUMENTS` cannot change its slug at all (FS-001), so the address a footer links to can be written before anything is published.
- **The test that the package offers addresses carries no docstring citing what it supersedes** (006's D4, "citing the specs it supersedes"). It is `tests/test_app.py::TestPackagedApp::test_it_offers_public_urls_for_a_project_to_mount`, which asserts that `mvp_compliance.urls` exists and that its `app_name` is `mvp_compliance`, with no docstring.
- **The pages ask for sign-in under Django's `LoginRequiredMiddleware`** (006's clarification that the pages are read by anyone, signed in or not; FR-005). No view in `mvp_compliance/views.py` is marked `login_not_required`, so a project that switches the middleware on sends visitors to sign in before they can read `DocumentView`. Issue https://github.com/django-mvp/django-mvp-compliance/issues/210 covers it.

### One page per document, the version chosen by `?version=`

- **The switcher is labelled with the version shown** (006's D6 and D7, "a 'Previous versions' dropdown"). After the third walkthrough the dropdown among the page's actions is the version switcher: a primary button labelled `v<number>` with the version shown, listing every published version newest first, the version shown marked (`document_detail.html`, `tests/test_views.py::TestVersionSwitcher`). Issue https://github.com/django-mvp/django-mvp-compliance/issues/206 reports that its accessible name is only the number.
- **Earlier versions share the document page's title** (006's FR-009, the version named in the line under the name). The line under the name is the page's lead, drawn in the shell's title area (`VersionLeadMixin.get_page_lead()`, `tests/test_views.py::TestPageLead::test_the_document_page`), but the browser title is the document's name on every `?version=` address. Issue https://github.com/django-mvp/django-mvp-compliance/issues/206 covers it.

### A superseded version, and the line under the name

- **The replaced-version alert is announced as an alert** (006's FR-010, "one alert row"). `document_detail.html` draws it with `c-alert`, which renders `role="alert"`, an assertive live region, for a notice that is part of the page as served. Issue https://github.com/django-mvp/django-mvp-compliance/issues/206 covers it.
- **The wording is marked with the visitor's language** (006's FR-019, pages render in the language active when requested). The page's strings follow the active language as FR-019 asks, but the wording, which is in the site's main language, carries no `lang` of its own. Issue https://github.com/django-mvp/django-mvp-compliance/issues/207 covers it.
- **A version that starts with its own heading gives the page two top-level headings** (006's edge case, "The page still serves the stored HTML unaltered"). The page serves it unaltered, as the edge case says, and the document's name is the page's own `h1`, so the page usually has two. Issue https://github.com/django-mvp/django-mvp-compliance/issues/208 covers it.

### The list of documents beside the wording

- **The list is django-mvp's side panel, a drawer on a narrow screen** (006's FR-004, "on a wide screen, in two columns"; 008's D1, "a card in a column of its own, pinned while the document scrolls"). `document_detail.html` draws the list in `c-mvp.page.side`, titled "Documents", from the `lg` breakpoint, where it sticks under the shell's header; below `lg` it is a drawer opened by the "Documents" button among the page's actions (`c-mvp.page.side.toggle`, `tests/test_views.py::TestDocumentList::test_a_button_among_the_actions_opens_the_panel_holding_the_list`). The list is alphabetical (`DocumentView.get_context_data`, `Document.objects.in_force().order_by("name")`). The comparison page carries a copy of the same list (FS-005); issue https://github.com/django-mvp/django-mvp-compliance/issues/209 proposes one component for both, and issue https://github.com/django-mvp/django-mvp-compliance/issues/206 reports that the panel is two nested landmarks with two names.

### Menus

- **The package adds to the account area's menu and to none of the project's** (006's Scope, "The package adds nothing to the host project's menus"; FR-014). `mvp_compliance/menus.py` adds a "Privacy" group to django-mvp's account area menu (FS-009), and no module names `AppMenu` or `MobileFooterMenu`, as 008's D2 narrowed the test to (`tests/test_views.py::TestNoMenuEntry::test_the_package_does_not_touch_the_menu_library`). Why: `docs/adr/0020-the-package-adds-to-the-account-areas-menu-and-to-none-of-the-projects.md`.
