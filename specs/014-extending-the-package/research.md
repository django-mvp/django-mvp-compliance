# FS-014 research

Built from:

- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/009-asking-to-agree/research.md (the opening paragraph; under "Planning notes", its opening line and the answer to "A reusable piece of a template is a Cotton component"; "The button's script"; "Strings". All of these are also carried by FS-008, which holds the rest of that file)

Each section below keeps its own numbers. The text comes from one old specification, 009 (asking a signed-in person to agree to what is outstanding), whose page is now FS-008 and whose template share is this specification; its section's "From 009." line says so. A file the text names beside it (`plan.md`) belonged to that old specification's own folder; its planning note is kept in [planning-notes.md](planning-notes.md). File and line references point at the code as it stood when the section was written.

## How this research was done

From 009.

The evidence behind the choices in its `plan.md`. Citations are to the packages the project
resolves in `.venv` (django-mvp 0.25.1) and to this repository at `origin/main` `b455695`.

## The row as a component

From 009.

Each note in [planning-notes.md](planning-notes.md), answered under its own words.

**"A reusable piece of a template is a Cotton component."** Adopted. The row is
`cotton/compliance/outstanding.html`, used once per document.

## The page's script and its strings

From 009.

### The button's script

The repository has no JavaScript test runner and its testing standard names none. The standard does
list "ids, `data-` attributes and other hooks that a script depends on" as tested, so the form's
id, the `data-required` mark on each required toggle and the script's tag are asserted from
Python. The script's behaviour is checked by eye on the running page when the pull request is reviewed.

### Strings

`tests/test_views.py::TestPageStrings` lists the page templates by name and checks every string in
them against the English catalog. The new page template joins that list. The row component lives
under `templates/cotton/`, which the test's glob does not reach, so the test's list of files grows
to include it.
