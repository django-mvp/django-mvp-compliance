# FS-011 decisions

Built from:

- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/012-copy-of-own-data/decisions.md (the opening, D1 and D2, which FS-012 also carries; D5, D12 and D14, which FS-012 also carries; D7, D8 and D10. D3, D4, D6, D9, D11 and D13 are in FS-012)
- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/012-copy-of-own-data/spec.md (its Clarifications, session 2026-10-21: whether the page exists for a project that has declared nothing, and whether this replaces ADR 0012, both of which FS-012 also carries. The other five are in FS-012)

Each section below keeps its own numbers. A D-number, an N-number, and an FR-, SC- or US-number, belongs to the old specification named in its section's "From" line: 012 (a person downloads a copy of their data), now FS-011 for declaring what the project holds about a person and FS-012 for the page and the copy. N1 to N3 name the maintainer's planning notes for that specification, kept in [planning-notes.md](planning-notes.md) where they bear on this one. A T-number names a task in that specification's task list. Where the text names an old specification in its "FS-0NN" form and means a subject the package has now, it carries the new number of the specification that holds that subject; where it means the old specification itself, the prefix is dropped. An R-number ("R11") is an item of `docs/ROADMAP.md`. An "Article" is an article of `CONSTITUTION.md`. A file the text names beside it (`spec.md`, `plan.md`, `tasks.md`, `sketch.md`) belonged to the old specification's own folder; the sketch is the working mock-up of the pages that was approved before anything was planned. Issue numbers are this repository's: #47 is the issue 012 was written for, #48 the issue for deleting an account (FS-013), and #116 the open issue on preparing a copy in the background. File and line references point at the code as it stood when each section was written; what the code does now is in "Where the code differs" at the end of this file.

## How these decisions were taken

From 012.

Ambiguities resolved while the spec was written, with the reasons. The short form of each is in
the spec's Clarifications.

## A declaration, and what an empty one means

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

## Reaching the project's data through the kinds it declares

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

## How a kind's records are laid out

From 012.

### D7 — A kind that is always one record says so

The design review offered to drop `single` and lay out any kind with one row as label and value
pairs. Kept: the approved screen shows a profile as pairs because a profile is always one record,
and a list of datasets that happens to hold one should still read as a table.

**ADR:** none — local to how the copy is laid out.

### D12 — A section records the kind that produced it

**Decision:** `PersonalDataSection` has a `kind` field, the dotted path of the declared kind, filled in by `PersonalDataCopy.collect`. The copy uses it to name the kind when a file cannot be opened or the kind's own template raises while the copy is written.

**Why:** the plan names the kind's path in every failure, but a section alone does not say which kind made it. Carrying the path with the section avoids a second mapping beside it.

**Revisit if:** sections are built anywhere other than `collect`, in which case the field is empty and the failure names no kind.

**ADR:** none — a field on an internal structure.

## What a value becomes

From 012.

### D14 — data.json holds stored values, the readable page their labels

**Decision:** a choice is written to `data.json` as its stored value and a relation as the related
row's key. `index.html` shows the choice's label and the related row's text. Both are carried in a
`Shown(value, text)`. The test that both parts hold the same records now compares the plain text
fields, because a choice is deliberately written differently in each.

**Why:** The maintainer's ruling when the pull request was reviewed, 2026-10-23. A label is translated, so a copy made in
German and one made in English held different data, and software could not match a label back to
what the project stores.

**ADR:** none — the shape of the data file, documented in the how-to.

## django-allauth

From 012.

### D5 — The page requires django-allauth to confirm identity

The sketch review asked for confirmation as a separate step, the way allauth guards its sensitive
pages. allauth's `reauthentication_required` does exactly that, and a page of the package's own
would be a second password form without allauth's rate limits, second factors or memory of when
a person last confirmed. allauth becomes an optional extra, and a system check reports a declared
copy on a site without it. Detail in research.md, "Confirming identity".

**ADR:** docs/adr/0028-a-person-confirms-who-they-are-with-django-allauth-before-a-copy.md

### D10 — django-allauth is exempt from deptry's unused-dependency rule

**Decision:** `django-allauth` is listed in deptry's `DEP002` ignore, as `django-mvp` is.

**Why:** the extra is declared in this story, and no package module imports allauth until T008. The
system check names allauth's app and middleware as strings.

**Revisit if:** T008's guarded import makes the ignore unnecessary, in which case remove it.

**ADR:** none — the ignore was removed once the page imported allauth.

## The how-to page

From 012.

### D8 — The how-to page lives under docs/how-to/

**Decision:** the page that tasks.md names `docs/personal-data.md` is
`docs/how-to/declare-what-the-project-holds-about-a-person.md`.

**Why:** the repository's check of the documentation layout refuses a new page outside `tutorial`, `how-to/`, `reference/` and
`explanation/`, and the page is a how-to. The older flat pages are not new, so they pass.

**Revisit if:** the flat pages are moved, or US-1 adds a reference page for the settings.

**ADR:** none — follows the documentation layout the repo already requires.

## Where the code differs

Checked against the code on the worktree. Each entry names the carried text and says what the code does instead.

### How a kind is written

- **No `file_fields`** (012's planning note N1, the example kind's `file_fields = ["upload"]  # copied into files/`). There is no such attribute. A `FileField` named in `fields` puts its file into the copy, as 012's research N1 already says: `PersonalData.get_value()` returns a `CopiedFile` for it through `get_copied_file()` in `mvp_compliance/personal_data.py`.
- **Where a file sits in the copy** (012's research, "What the sketch needs and faked, answered", the row on unique file paths: `files/<kind key>/<record pk>/<file name>`). `PersonalData.get_copied_file()` places it at `files/<key>/<record key>/<field name>/<file name>`. The field's name is in the path, so two file fields of one record holding files of the same name do not collide either, and the record's key is passed through `get_valid_filename` so it cannot climb out of its folder (`tests/test_personal_data.py::TestPersonalDataCopy::test_two_file_fields_of_one_record_with_the_same_name_are_both_kept`, `::test_a_record_key_cannot_climb_out_of_its_folder`).
- **A kind's key** (not named in the old text beyond "kind key"). `PersonalData.key` is the class name in lower case; a subclass may set its own. The key names the kind's section in both parts of the copy and its folder for files, and `agreements` is taken by the package's own section (`AGREEMENTS`).
- **Heading and description are read without gathering, but not on the copy page** (012's research, "What the sketch needs and faked, answered", first row: "The page instantiates the classes and reads them"; N1, "`heading` and `description` are what the page and the copy show for the kind"). The copy page lists no kinds (`personal_data.html`); the readable part of the copy shows each kind's heading and description; the page for deleting an account lists the kinds by both, gathering nothing (FS-013).

### Reading the declaration

- **How often the kinds are imported** (012's research N1: "the list is loaded with `import_string` and instantiated once per request"). `get_personal_data()` imports and instantiates every declared kind each time it is called. The copy page calls it once when a copy is made (`PersonalDataView.get_kinds`), and `deletion_offered()` calls it when the URLconf is imported and each time the account area's menu is drawn, since the "Delete account" entry is offered under that check (`mvp_compliance/menus.py`, FS-013). `deletion_offered()` swallows any failure, so a kind that fails to import removes the deletion page quietly: issue https://github.com/django-mvp/django-mvp-compliance/issues/230.

### The checks

- **More than the old text named** (012's research, "Confirming identity": a check for allauth; spec: a declaration that names something that cannot be found or used). `check_personal_data()` in `mvp_compliance/checks.py`, registered from `MvpComplianceConfig.ready()`, reports `mvp_compliance.E005` (the setting is not a list or tuple), `mvp_compliance.E006` (a path that does not name a `PersonalData` subclass, and a kind whose key an earlier kind or the package's own section already has), `mvp_compliance.E007` (a field a kind's model lacks) and `mvp_compliance.E008` (allauth's account app or its middleware missing), and nothing while the setting is absent. `mvp_compliance.E009`, on how kinds are deleted, is FS-013's.
- **Declarations that pass the checks and fail on every request**: a many-to-many or reverse relation in `fields`, a kind with a `model` that does not override `get_queryset`, a key that is not a slug, and an import that fails with anything other than `ImportError`: issue https://github.com/django-mvp/django-mvp-compliance/issues/214. A second condition under one check id (E006 and E008 each cover two), and no check that allauth's URLs are mounted: issue https://github.com/django-mvp/django-mvp-compliance/issues/227.
- **E008 names only the copy** ("The page that gives a person a copy of their data needs allauth"). The page for deleting an account needs it as well (FS-013): issue https://github.com/django-mvp/django-mvp-compliance/issues/225.

### django-allauth

- **"Imported only by the module the page lives in"** (012's research, "Confirming identity"). `mvp_compliance/views.py` imports `reauthentication_required` at module level inside `try`/`except ImportError`, with a stand-in decorator when allauth is absent. With allauth installed in the environment but not in `INSTALLED_APPS`, the import raises `RuntimeError`, not `ImportError`, and every address of the package fails: issue https://github.com/django-mvp/django-mvp-compliance/issues/227.
- **The deptry exemption** (012's D10) has been removed, as its ADR line says: `[tool.deptry.per_rule_ignores]` in `pyproject.toml` lists only `django-mvp` under `DEP002`. allauth is the optional extra `personal-data` and a development dependency.
