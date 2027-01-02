# FS-004 research

Built from:

- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/006-documents-readable-as-pages/research.md (the opening, R1, R2 and R4; R3, the slug in the admin, is in FS-002)
- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/008-agreed-documents-in-account-area/research.md (the opening and "What the existing tests say about menus", which FS-009 also carries; every other section is in FS-009, and "The address, and a slug that could take it" in FS-001)

Each section below keeps its own numbers. A D-number, and an FR-, SC- or US-number, belongs to the old specification named in its section's "From" line; a T-number names a task in that specification's task list, and a code such as SPEC-001 names a finding of the design review recorded in that specification. The old specifications are named by their numbers: 006 (documents and their versions readable as pages of the site), now FS-004 apart from its slug rules (FS-001), its slug in the admin (FS-002) and its template overrides (FS-014), and the share taken from 008 (what a person has agreed to, in their account area: the document list moved into a column of its own, and the menu test), whose other material is in FS-009 and FS-001. Where the text names an old specification in its "FS-0NN" form and means a subject the package has now, it carries the new number of the specification that holds that subject; where it means the old specification itself, the prefix is dropped. In 006's research, R1 to R4 name its own sections; every other R-number ("R2", "R4", "R7") is an item of `docs/ROADMAP.md`. An "Article" is an article of `CONSTITUTION.md`. A file the text names beside it (`spec.md`, `plan.md`, `tasks.md`, `sketch.md`) belonged to the old specification's own folder. Issue and pull request numbers are this repository's: #58 is the issue 006 was written for, #66 the issue 008 was written for, and #71 the open issue on the design of the document page. File and line references point at the code as it stood when each section was written.

## How this research was done

From 006.

The questions the design rests on, each answered from the code on main or from the packages as the
project resolves them (Django 6.1.1 and django-mvp 0.24.0 in the development virtualenv), never from
recollection.

From 008.

The evidence behind the choices in `plan.md`. Citations are to the packages the project
resolves in `.venv` (Django 6.1.1, django-mvp 0.25.0, django-flex-menus 0.4.6) and to this
repository at `origin/main` `33eb41a`.

There are no planning notes for this feature. The inputs are the specification and
`sketch.md`.

## Rendering inside the django-mvp shell

From 006.

### R1 — What does a page need to render inside the django-mvp shell?

**Question.** FR-012: every page renders in the shell with no template written by the project.

**Finding.** mvp's views resolve the view's own template first and fall back to a packaged one
(`mvp/views/base.py`, `BaseTemplateNameMixin`). `page_view.html` extends `base.html` and exposes
`page.header`, `page.title`, `page.actions`, `page.content` and `page.footer` blocks.
`detail_view.html` extends it and fills `page.actions` from the view's `directory`. A package template
that extends `page_view.html` and fills `page.content` therefore gets the whole shell.

Rendering the shell also needs the host project's `FLEX_MENUS` renderers. Without them, rendering
any MVP view in the demo raises `ValueError: Renderer 'sidebar' not found in FLEX_MENUS['renderers']`
(probed on this branch's base, 2026-09-26). That is host-project configuration and mvp's documented
install step, so it belongs in the demo and test settings, not the package.

**Consequence.** Templates extend `page_view.html`, fill `page.content` only, and the detail views
set `directory = []` so no edit or delete link is drawn. `demo/settings.py` and `tests/settings.py`
gain `FLEX_MENUS`.

### R2 — Does the prebuilt stylesheet style rendered Markdown?

**Question.** A version's HTML is plain headings, paragraphs, lists and tables. It needs readable
styling without the project writing CSS.

**Finding.** mvp ships the Tailwind typography plugin. `prose` and `not-prose` are present;
`prose-lg` and `prose-invert` are not (mvp `docs/utility-classes.md`, *Typography*). `max-w-prose`
also ships.

**Consequence.** The wording is wrapped in `prose`. No size or colour modifiers.

## The dates a version was in force

From 006.

### R4 — How are the dates a version was in force derived?

**Question.** FR-003 and FR-010 need "in force from" and "replaced on" for each version.

**Finding.** `published_at` is set once, at publication, and never changes (Article XII). Versions of
a document are published one at a time under a lock in `publish()`, so publication order is
`published_at` order. The version that replaced another is the next one published.

**Consequence.** "In force from" is `published_at`. "Replaced on" is the `published_at` of the next
published version of the same document, annotated in one `Subquery`. Nothing new is stored.

## Menus

From 008.

### What the existing tests say about menus

`tests/test_views.py::TestNoMenuEntry` guards 006's FR-014, "the package MUST NOT add anything to
the host project's menus or navigation". Its second test refuses any mention of `flex_menu` in the
package. 008's FR-011 requires an entry in the account area's menu, which is django-mvp's and
exists to be added to. The two requirements do not conflict. The test is wider than the requirement
it guards and has to be narrowed to what 006 asked for: the project's own menu, `AppMenu`, is
never touched.

`TestPageStrings` lists the page templates by name and checks every string against the `en`
catalog. Both follow the new templates.
