# FS-008 research

Built from:

- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/009-asking-to-agree/research.md (all of it: the opening, "Planning notes", every section under "What the prototype left to find a way to meet", and "Not needed"; the opening and "Recording several acceptances at a cost that does not grow" are also carried by FS-007; the opening, the opening line of "Planning notes" with its answer to the note on Cotton components, "The button's script" and "Strings" are also carried by FS-014)
- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/010-site-wide-agreement-check/research.md (all of it: the opening and every section)
- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/014-comparing-versions/research.md (the opening, "Planning notes" N2, "The sketch", "Reconciling with #132" and "What already exists"; this specification's share of "The sketch" and "What already exists" is their rows about the page that asks, and both sections are carried whole so that neither is shortened; FS-005, which holds the rest of that file, carries the opening, N2, "The sketch" and "What already exists" too)

Each section below keeps its own numbers. A D-number, and an FR-, SC- or US-number, belongs to the old specification named in its section's "From" line; a T-number names a task in that specification's task list, and N2 names one of the maintainer's notes on 014's prototype. The old specifications are named by their numbers: 009 (asking a signed-in person to agree to what is outstanding) and 010 (applying the agreement check across the whole site), all of both now FS-008, apart from replacing the page's template, which is FS-014; and 014 (comparing two versions of a document), whose share here is the comparison offered on the page that asks, the rest being in FS-005, FS-009 and FS-010. 010 amended three of 009's requirements (FR-008, FR-012 and FR-018) on when the page lets a person go; the specification states the rule as it now stands, and 009's text below keeps the rule it was written to. Where the text names an old specification in its "FS-0NN" form and means a subject the package has now, it carries the new number of the specification that holds that subject (old FS-003, the acceptance record, is FS-007 here, and old FS-008, the account area's list, is FS-009); where it means the old specification itself, the prefix is dropped, so "009" and "010" are the two old specifications this one is built from. An "Article" is an article of `CONSTITUTION.md`. A file the text names beside it (`spec.md`, `plan.md`, `tasks.md`, `sketch.md`, `planning-notes.md`) belonged to the old specification's own folder, except that the planning notes of 009 and 014 that bear on this page are kept in [planning-notes.md](planning-notes.md). Issue and pull request numbers are this repository's: #86 is the issue 009 was written for, #87 the issue 010 was written for, #132 the issue for the summary of what changed and #133 the issue 014 was written for. Every R-number ("R4", "R5", "R6", "R10") is an item of `docs/ROADMAP.md`. File and line references point at the code as it stood when each section was written.

## How this research was done

From 009.

The evidence behind the choices in its `plan.md`. Citations are to the packages the project
resolves in `.venv` (django-mvp 0.25.1) and to this repository at `origin/main` `b455695`.

From 010.

The evidence behind the choices in its `plan.md`. Citations are to the packages the project
resolves in `.venv` (Django 6.1.1, django-mvp 0.25.1) and to this repository at `origin/main`
`a84554f`, which carries 009 as delivered.

There is no `planning-notes.md` and no `sketch.md` for this feature. The specification names the
things planning has to settle, and each has a section here.

From 014.

Written against main at 129adef, which carries the summaries of what changed (#132), and the
approved sketch.

## What the maintainer asked for on the prototype

From 009.

Each note in [planning-notes.md](planning-notes.md), answered under its own words.

**"A list row carries no status badge."** Not adopted for this page. The review of the prototype
asked for "Required" and "Optional" as badges on each row, by name, which overrules the standing
rule here (sketch.md, *What was ruled by eye*). The rule stands everywhere else.

**"An alert goes above the page title."** Adopted. The three messages sit in `page_view.html`'s
`page.header` block, which django-mvp places above the title block.

**"A form never starts with a titled fieldset."** Adopted. The form holds a list and a button.
`c-form.field` draws a toggle as a label wrapped round its input, with no fieldset.

**"A reusable piece of a template is a Cotton component."** Adopted. The row is
`cotton/compliance/outstanding.html`, used once per document.

From 014.

### N2 — "Keep stuff like this generic. 'See what's changed' is perfectly adequate."

**Adopted.** Every link that opens a comparison uses that one string, with no version number. The
comparison names both versions itself (FR-007), so nothing is lost. Recorded as D12.

## Recording a submission, and knowing it was recorded

From 009.

### Recording several acceptances at a cost that does not grow

`Acceptance.objects.record()` (`models.py:872`) costs two notice checks, a read and a write for
each call, inside a savepoint, so a loop over it grows with the documents agreed to and breaks FR-023. The queryset already
has what a batch needs: `AcceptanceQuerySet.bulk_create()` (`models.py:773`) refuses a batch
naming a notice's version in one query, and the model has a unique constraint over
`subject` and `version` (`one_acceptance_per_person_per_version`). `bulk_create(...,
ignore_conflicts=True)` therefore writes every new acceptance and passes over one that already
exists, in one statement. The suite runs on SQLite. PostgreSQL does the same with `ON CONFLICT DO
NOTHING`. Oracle cannot ignore conflicts and raises, which the documentation says. That gives a batch the same guarantees
FS-007 gives one acceptance: one record per person and version, an existing record untouched, no
acceptance of a notice or of a draft. A manager method beside `record()` holds it, so FR-004's
"through the recording FS-007 provides" stays true.

`bulk_create()` does not call `save()` and sends no `pre_save`. Nothing in the package listens
for one.

### One submission stored together or not at all

One `bulk_create` is one statement up to the backend's batch size, about two hundred rows on
SQLite. Past that it is several, and the view's `transaction.atomic()` is what keeps FR-010.

### Knowing the record was written

After the write the view asks `Document.objects.outstanding_for(user)` again and decides from the
answer (FR-008). `outstanding_for()` is one query with a subquery (`models.py:94`), and
`in_force()` adds one prefetch for the current versions (`models.py:79`), so the page costs two
queries for its documents whatever their number.

### Which errors are a failed write

`django.db.DatabaseError` covers a database that cannot store the row. `RecordError` covers a
version that became a notice's between the page asking what is outstanding and the write. Both
leave nothing recorded. Anything else is a defect and is left to raise.

The list is not locked for the length of a request. A version replaced, or a document made a
notice, between the read and the write is not passed over by the write itself: an acceptance of the
version just replaced can be stored. It is a true record of what the person agreed to, it settles
nothing, and the second read keeps them on the page with the version now in force. Closing the
window would need a row lock SQLite does not have, and no requirement here asks for it
(decisions.md D19).

### Reporting the failure to the project

Django routes `logger.exception()` through the project's `LOGGING`. Under Django's default
configuration the `mail_admins` handler sits on the `django` logger only, so a record on
`mvp_compliance.views` reaches standard error and nothing else. A project that mails or forwards
its errors attaches a handler to that logger, and the documentation says so. The package logs on `mvp_compliance.views` at error level
with the traceback, and shows the person a fixed sentence (FR-011). No signal and no setting.

## The destination

From 009.

### The destination

`django.utils.http.url_has_allowed_host_and_scheme` is what Django's own sign-in view uses to
refuse an address on another host, and `django.shortcuts.resolve_url` turns a setting holding a
path or a URL name into an address. The parameter is `next`, the name Django's sign-in uses.
`LoginRequiredMixin` sends an anonymous visitor to sign in with the full path as `next`, query
string included, so the destination survives signing in with no code of ours (FR-007).

Django's `LOGIN_REDIRECT_URL` is not reused for the default: its own default, `/accounts/profile/`,
is an address most projects do not serve. The package's setting is
`MVP_COMPLIANCE_AGREEMENT_REDIRECT_URL`, defaulting to `/`.

## The page's address

From 009.

### The address and the slug

As FS-009 found for `agreed/`: a fixed route ahead of `<slug:slug>/` never answers with a
document, and `Document.RESERVED_SLUGS` with the `unreserved_slug` validator refuses the slug in
forms. The validator is unchanged and reads the set when it runs, so adding a member needs no
migration. `makemigrations --check` is clean with `agree` added.

## Required and optional, and which documents stop a person

From 009.

### Required and optional rows

The approved page marks each row "Required" or "Optional", sends a person on once nothing required
is left, and reads "Continue" when nothing on it is required. Which documents are required is
decided by the site-wide check (#87), which is not built. Until it is, every outstanding document
is required, which is what this specification says. The view asks one method, per document,
whether it is optional, and the method answers no. The demo project overrides that method in its
own view so the approved screens stay reachable. The site-wide check replaces the method's body
when it lands. See decisions.md D16.

From 010.

### What 009 delivered that this feature builds on

- `AgreementView` (`mvp_compliance/views.py`) lists what `Document.objects.outstanding_for(user)`
  returns and marks each entry with `is_optional(document)` (`views.py:228`), which answers no.
  `post()` already sends a person on when every remaining entry is optional, and `get()` redirects
  only when there are no entries at all (`views.py:319`).
- The page's address is `mvp_compliance:agree`, and the destination travels as `next`
  (`views.py:266`). A destination on another host, or the page itself, is replaced by
  `MVP_COMPLIANCE_AGREEMENT_REDIRECT_URL`.
- 009's decisions D16 and D22 name this feature as the one that replaces the body of
  `is_optional()` and decides what a visit with only optional documents does.
- The demo routes `legal/agree/` to its own `DemoAgreementView` ahead of the package's include
  (`demo/urls.py`), so that address resolves outside the `mvp_compliance` namespace. The check has
  to treat it as the page that asks all the same.

### Which documents stop a person

`DocumentQuerySet.outstanding_for()` (`models.py:94`) is one query with a subquery. Narrowing it
with `.filter(enforced=True)` keeps it one query, and `.exists()` on that is what the check asks.
A notice and a document with nothing in force are already left out by `outstanding_for()`, so
neither can stop anybody whatever its `enforced` says (FR-011).

The page that asks reads `outstanding_for()` once for everything it lists and takes each entry's
`enforced` from the row, so its required entries are by definition the rows the narrower queryset
returns. A test asserts the two sets are the same (FR-015).

## What changed since a person last agreed, beside each row

From 014.

### The sketch

#### What the screens need from the code

| Need | How it is met |
|---|---|
| A word-by-word comparison of two stored HTML texts, keeping structure, keeping a removed paragraph or list item whole, well under a second for 15,000 words | `Comparison` in `mvp_compliance/comparison.py`, built on `difflib.SequenceMatcher`, in two passes (below) |
| Both versions with their dates in force, the document's versions for the pickers | One query: `document.versions.published().with_replaced_at()`, already used by the document's page |
| The version in force on a document's page, for the replaced-version alert | Already in that query's result: the version with no `replaced_at`. No extra query |
| The newest version a person accepted, on the account area's list | Already loaded: the acceptances are ordered newest first per document (`of_agreed_documents`) |
| The same on the page asking to agree, in one query for the page | A query over the person's acceptances of the listed documents, ordered newest first, kept in `get_entries` beside #132's query |
| On the staff page, each acceptance's version | `AcceptanceEntry` gains `version_id`. `produce()` already loads the version, so no query is added |

#### What the sketch faked, and what becomes of it

| Faked | Becomes |
|---|---|
| The comparison has no tests and its thresholds were tuned by eye | Tests per FR-002 to FR-006 and FR-009, with the thresholds named as class attributes |
| The staff page's link is added by wrapping entries, with an extra query | `AcceptanceEntry.version_id`, and the template reverses the admin address. `with_version_links` is deleted |
| The agree page reads earlier acceptances in `get_context_data` | Moved into `get_entries`, so the entries carry it like `changes` |
| The stylesheet is linked from the comparison page only | Kept: the marks occur nowhere else |
| New strings are not in the catalogue | Added to `locale/en/LC_MESSAGES/django.po`, and the page-strings test lists the new template |
| A bare `compare/` address compares the version in force with the one before it | Removed. FR-009 asks for an address built from the two versions, and nothing links to a bare one. Both numbers are required, and either missing answers "not found" |

### Reconciling with #132

The page asking to agree shows the summaries of what changed (#132) and the comparison link side
by side in each row: the link sits under "View document in full", the summaries under it. Neither
reads the other. Both are computed in `get_entries`.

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

## Where the check runs

From 010.

A middleware class with `__init__(get_response)` and `__call__(request)`, the shape Django's own
middleware has. It needs `request.user`, so it sits after
`django.contrib.auth.middleware.AuthenticationMiddleware`. Deciding in `__call__` and not in
`process_view` means an address that resolves to nothing is treated like any other address and the
person is redirected, and never served a "not found" page from a site they may not use yet.

## Where "nothing stops this user" is remembered

From 010.

In the session, as the time the finding was made, a POSIX timestamp. A number, because the default
session serializer is plain JSON and refuses a `datetime` (`django/core/signing.py:164`). The time
it was made and not the time it expires, so a project that shortens the delay is not held to
findings stored under the longer one.

- The specification assumes Django's sessions (Assumptions). The check reads `request.user`, which
  loads the session and the user row the first time anything in the request asks for it
  (`django/contrib/auth/middleware.py:41`, `django/contrib/auth/__init__.py:278`), exactly as any
  page that shows the user does. Reading one more key after that costs no query. A view that never
  touches the user or the session now has both read for it, and the documentation says so.
- Writing the key marks the session modified, so it is saved once, on the request that ran the
  check. That is the one request per delay SC-004 allows a query on.
- `django.contrib.auth.login()` flushes a session that belonged to a different user
  (`django/contrib/auth/__init__.py:187`) and `logout()` always flushes
  (`__init__.py:241`), so the finding never passes from one account to another.
- The cache framework was the alternative. Its default backend is per-process memory, which would
  make the delay depend on which worker answers, and the specification rules out assuming shared
  infrastructure (Clarifications, the delay).

Only the clear finding is stored (FR-023). A user who is being stopped has nothing stored and is
asked about on every request, so an acceptance lets them through on the very next one.

## What letting an account past costs

From 010.

A name in the settings is compared with `user.get_username()` and costs nothing.

`user.has_perm()` reads the account's permissions from the database on first use in a request and
keeps them for that request only (`django/contrib/auth/backends.py:174-178`). The check therefore asks it last, and only of a user the
outstanding query has just said would be stopped. A user with nothing enforced outstanding is never
asked, which is what US-5 scenario 6 and FR-021 require. A permission holder who does have
something outstanding costs the outstanding query and the permission read on each request until
they accept. That finding is deliberately not remembered: US-5 scenario 5 has an account whose
permission is taken away redirected on its next request. The documentation says a named account is
the cheaper of the two for an automated account.

A superuser passes `has_perm()` for every permission, so a superuser is let past (decisions.md D6).

The permission is declared in `Document.Meta.permissions`, beside `publish_version` on `Version`
(`models.py:460`), and is created by the same migration that adds the field.

## Which addresses stay reachable

From 010.

Asked only about a user who would otherwise be redirected, so none of it costs anything for
anybody else.

- **The package's own addresses**: `resolve(request.path_info)` and a look at
  `match.app_names`. A path prefix would not do: a project that mounts the package at the root
  would make every address a package address.
- **The page that asks**: also matched by its path, `reverse("mvp_compliance:agree")`, because a
  project may route that address to its own subclass of the view ahead of the include, as the demo
  does.
- **Signing out**: by the name the address is registered under. django-mvp registers
  `account_logout` (`mvp/urls.py:57`), Django's own `django.contrib.auth.urls` registers `logout`,
  and the admin registers `admin:logout`. A project that signs people out anywhere else lists the
  address (spec, Edge Cases).
- **Static and media files**: `STATIC_URL` and `MEDIA_URL` when they are paths on this site. A
  value that names another host never reaches the application. Django returns an unset `MEDIA_URL`
  as the script prefix, `/` in most projects (`django/conf/__init__.py:220-232`), and this
  repository's test and demo settings leave it unset, so a value equal to the site root has to
  cover nothing or the check would stop nobody.
- **The project's list**: each entry covers itself and what is beneath it, compared a path segment
  at a time, so `/help/` covers `/help/faq/` and not `/helpful/` (US-4 scenario 4).

## A request for part of a page

From 010.

django-mvp 0.25.1 ships an optional `HtmxFormMixin` (`mvp/views/htmx.py`) and loads no htmx of
its own. A project that uses it makes htmx requests, which carry the header `HX-Request: true`.
By htmx's documentation, the browser follows a 3xx before htmx sees it and htmx swaps whatever comes
back into the page, so a plain redirect would put the page that asks inside the page the person was
on, and a 200 response with an `HX-Redirect` header makes htmx navigate the whole window instead.
Neither can be cited from the resolved packages, which ship no htmx. The header is two lines to set, so the
package does not take `django-htmx` as a dependency for it (Article VII).

A request made by some other script cannot be told apart from an ordinary one. It gets the ordinary
redirect, and the documentation says so.

No return address is passed for an htmx request for part of a page. The address asked for is a
fragment, and returning a person to a fragment is not returning them to where they were (FR-004).
A boosted link is the exception: django-mvp can boost its sidebar links (`mvp/config.py:66`), and
such a request is a `GET` for a whole page that carries `HX-Boosted: true`, so its address is
passed like any other.

## The return address

From 010.

`request.get_full_path()` for `GET` and `HEAD`, passed as `next` and percent-encoded. Nothing for
any other method. `AgreementView.get_destination()` already refuses anything that is not on the
same host, so the middleware adds no check of its own.

## Reporting a misconfigured check

From 010.

Django's system check framework, registered from `MvpComplianceConfig.ready()`. Three errors, each
raised only when the middleware is in `MIDDLEWARE`:

- the page that asks does not reverse, with the `include()` line to add;
- no `AuthenticationMiddleware`, or a subclass of it, comes before the check, with where to move
  it. Each earlier entry is imported and compared with `issubclass`, so a project's own subclass
  passes;
- either list setting is a string. `"mon" in "monitoring"` is true, and the first character of
  `"/help/"` is `/`, so a string in place of a list lets past or keeps reachable far more than was
  meant. Django refuses a string for its own list settings for the same reason
  (`django/conf/__init__.py`, `tuple_settings`).

At run time the middleware lets a request through when `request` has no `user` or the page does not
reverse, so a misconfigured project stops nobody and loops nobody (US-1 scenario 12).

## The migration

From 010.

`0001_initial` shipped in v0.1.0 and is fixed. This feature adds one migration, `0002`, holding
`AddField` for `enforced` with `default=True` and the `AlterModelOptions` that declares the
permission. A column added with a default gives every existing row that default, so every existing
document is enforced after upgrading and nothing else is touched (FR-024). No `RunPython`: the test
in `tests/test_migrations.py` that forbids one stays as it is.

The test that migrates back to `0001` and forward again cannot run inside the transaction
`django_db` wraps a test in, because SQLite's schema editor refuses to
(`django/db/backends/sqlite3/schema.py:28-38`). It is marked `django_db(transaction=True)` and
migrates to the latest again in a fixture's teardown, so a failure cannot leave the schema behind
for the tests after it.

## Time in tests

From 010.

The repository has neither freezegun nor time-machine. The middleware reads the time through
`django.utils.timezone.now()`, which tests patch with `unittest.mock`. No dependency is added.

## The demo

From 010.

The demo's `DEMO_OPTIONAL_DOCUMENT_SLUGS` and `DemoAgreementView.is_optional()` were 009's
stand-in for enforcement. They go, and the seed command sets `enforced=False` on the same document.
`DemoAgreementView.record_agreed()` stays, since it is how the failed write is shown. The demo's
settings gain the middleware and a named account, and the seed command gains an account that holds
the permission through a group. No address is listed: the demo's landing page is the site root, and
an entry of `/` covers every address.

## What already exists, and what was not needed

From 014.

### What already exists

```
word-by-word comparison            · 4, standard library · difflib.SequenceMatcher
HTML tokenising                    · 7, new · searched mvp_compliance/, nh3 (only sanitises), markdown (only renders), django.utils.html (escapes only); a regular expression over sanitised HTML is enough
escaping the hidden label          · 4, Django · django.utils.html.escape
the comparison page's shell        · 2, this repo · DocumentView's template, its side list and actions slot
version pickers                    · 3, package · c-mvp.dropdown, as the version switcher uses it
the version card                   · 3, package · c-mvp.card and daisyUI's list, as the agree page uses them
"nothing to mark" alert            · 3, package · c-alert
the marks' look                    · 7, new · the prebuilt stylesheet has no rule for ins or del and no colour-with-opacity utility (checked in mvp/static/css/django-mvp.css); a nine-line stylesheet using the theme's colours
versions with dates in force       · 2, this repo · VersionQuerySet.published().with_replaced_at()
newest accepted version, account   · 2, this repo · AgreedDocumentsView.get_entries, already ordered newest first
newest accepted version, agree     · 2, this repo · Acceptance.objects.for_person
admin address of a version         · 4, Django · the admin's named URL admin:mvp_compliance_version_change
permission to view a version       · 4, Django · {{ perms.mvp_compliance.view_version }}
```

From 009.

### Not needed

- No new dependency.
- No migration.
- No new model field, so Article XIV asks for nothing.
