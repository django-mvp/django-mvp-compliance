# FS-009 research

Built from:

- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/008-agreed-documents-in-account-area/research.md (the whole file: the opening and "What the existing tests say about menus", which FS-004 also carries, and "The address, and a slug that could take it", which FS-001 also carries)
- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/014-comparing-versions/research.md (the opening, which FS-005 also carries; "Planning notes": N1, and N2, which FS-005 and FS-008 also carry; from "The sketch" the row on the account area's list, and from "What already exists" the row "newest accepted version, account", which FS-005 carries in full)

Each section below keeps its own numbers. A D-number, and an FR-, SC- or US-number, belongs to the old specification named in its section's "From" line: 008 (what a person has agreed to, in their account area), now FS-009 apart from the reserved slug (FS-001) and the document list moved into a column of its own (FS-004); 014 (comparing two versions of a document), now FS-005 apart from the offers on the agree page (FS-008), in the account area (FS-009, its share here) and on the staff page (FS-010). Two sections may carry the same D-number when they come from different old specifications; the "From" line above them says which. A T-number names a task in that specification's task list. N1 and N2 name the maintainer's notes on the prototype of 014, kept in [planning-notes.md](planning-notes.md) where they bear on this specification. Where the text names an old specification in its "FS-0NN" form and means a subject the package has now, it carries the new number of the specification that holds that subject; where it means the old specification itself, the prefix is dropped. An R-number ("R4", "R9") is an item of `docs/ROADMAP.md`. An "Article" is an article of `CONSTITUTION.md`. A file the text names beside it (`spec.md`, `plan.md`, `tasks.md`, `sketch.md`) belonged to the old specification's own folder. Issue and pull request numbers are this repository's: #66 is the issue 008 was written for, #133 the issue 014 was written for, #132 the issue for the summary of what changed, and #71 the open issue on the design of the document page. File and line references point at the code as it stood when each section was written; what the code does now is in [decisions.md](decisions.md), "Where the code differs".

## How this research was done

From 008.

The evidence behind the choices in `plan.md`. Citations are to the packages the project
resolves in `.venv` (Django 6.1.1, django-mvp 0.25.0, django-flex-menus 0.4.6) and to this
repository at `origin/main` `33eb41a`.

There are no planning notes for this feature. The inputs are the specification and
`sketch.md`.

From 014.

Written against main at 129adef, which carries the summaries of what changed (#132), and the
approved sketch.

## What the maintainer asked for on the prototype

From 014.

### N1 — The account area's alert is "far too cramped"

**Adopted.** Applied in the sketch's second round and approved. The alert's text and its buttons
sit in one column, buttons on their own line. The build keeps the template as approved.

### N2 — "Keep stuff like this generic. 'See what's changed' is perfectly adequate."

**Adopted.** Every link that opens a comparison uses that one string, with no version number. The
comparison names both versions itself (FR-007), so nothing is lost. Recorded as D12.

## The address

From 008.

### The address, and a slug that could take it

The package's URLconf has one route, `<slug:slug>/` (`mvp_compliance/urls.py`). A fixed route listed
ahead of it wins, so `agreed/` placed first never answers with a document. That settles the second
half of FR-014 by itself.

The first half, refusing the slug, has an existing seam: `Document.slug` carries the field validator
`lowercase_slug` (`models.py:37`, `models.py:145`), which the admin's form runs. A second validator
on the same field refuses a reserved slug in the same place and with the same mechanics. A field's
validators are part of its deconstruction, so this needs a schema-only migration that changes no
column.

A document already published under the slug `agreed` before the upgrade would stop being reachable,
and its slug is frozen (`Document.save()`, `models.py:175`). No route in the package can repair
that, so the CHANGELOG has to say it.

## A project without the account area

From 008.

### A project without the account area

django-mvp's account area is mounted by including `mvp.urls`, and its landing page is the
un-namespaced name `account-center` (`mvp/views/account.py:52`, django-mvp
`docs/account-center.md`). There is no setting. Whether the area is mounted is therefore the
question "does `account-center` reverse".

- The menu entry: `AccountCenterMenu` (`mvp/menus.py:174`) is a module-level menu that always
  exists, so appending to it is safe in any project. An entry whose `view_name` does not reverse is
  made invisible when the menu is processed (`flex_menu/menu.py:397-404`), and its parent keeps
  only visible children. So in a project that does not mount
  the package's pages the entry disappears with no code of ours.
- The page: in a project that mounts the package's pages and not the area, nothing would draw the
  menu, but the address would still answer and its trail would fail to reverse `account-center`.
  FR-013 wants the page absent. The view has to answer "not found" itself.

## Inside the account area, and its menu

From 008.

### How the page comes to sit inside the account area

A page served from another app's URLs is treated as part of the area when `AccountCenterMenu` marks
it current: `MountedApp.claiming_menu()` (`mvp/mounted.py:286`) returns the first mounted app whose
processed menu has a selected item. A menu item declared with a `view_name` is selected by the request's resolved view name
(`flex_menu/menu.py:618-621`).
The prototype confirmed it on the running page: the sidebar swapped to the area's menu and the entry
was marked current. The layout is `mvp/account/base.html`, whose `account.content` block the page
fills.

### What the existing tests say about menus

`tests/test_views.py::TestNoMenuEntry` guards 006's FR-014, "the package MUST NOT add anything to
the host project's menus or navigation". Its second test refuses any mention of `flex_menu` in the
package. 008's FR-011 requires an entry in the account area's menu, which is django-mvp's and
exists to be added to. The two requirements do not conflict. The test is wider than the requirement
it guards and has to be narrowed to what 006 asked for: the project's own menu, `AppMenu`, is
never touched.

`TestPageStrings` lists the page templates by name and checks every string against the `en`
catalog. Both follow the new templates.

## The queries

From 008.

### The queries

Two queries build the page whatever its length:

1. the person's acceptances of documents people agree to, joined to version and document
   (`Acceptance.objects.for_person(user)`, `models.py:814`, narrowed by `Document.Kind.AGREED`);
2. the versions in force of the documents found (`Version.objects.current()`).

`Document.objects.outstanding_for()` (`models.py:76`) answers a wider question, every document
including those never accepted, and returns documents and not versions. The page needs the version
in force's number and date for its statement, so it is not reused.

## What the page needs, and where each comes from

From 008.

| Need (sketch.md) | Met by |
|---|---|
| Every acceptance of a document people agree to, with number, status, name, slug, date | query 1 |
| Grouped by document, documents by name, versions newest published first | ordering on query 1, grouped in the view |
| The version in force and whether it was accepted | query 2 compared with query 1 |
| A fixed number of queries | two, asserted with one acceptance and with fifty |
| An address no slug can take | fixed route first, plus the slug validator |
| A menu entry only when both are mounted | the menu drops an unresolvable entry; the view answers "not found" without the area |
| Sign-in redirect | `LoginRequiredMixin` |
| The few shown first and the rest folded (FR-019) | split in the view |

From 014, the sketch's table "What the screens need from the code", the row for this page.

| Need | How it is met |
|---|---|
| The newest version a person accepted, on the account area's list | Already loaded: the acceptances are ordered newest first per document (`of_agreed_documents`) |

From 014, "What already exists", the row for this page.

```
newest accepted version, account   · 2, this repo · AgreedDocumentsView.get_entries, already ordered newest first
```

## No new dependency

From 008.

Everything used is already required: Django, django-mvp and the menu library django-mvp depends on.
`flex_menu` is imported directly for `MenuItem`, as django-mvp's own documentation shows, so it
becomes a direct dependency in `pyproject.toml` to keep `deptry` clean.
