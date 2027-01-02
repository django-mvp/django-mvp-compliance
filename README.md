# Django MVP Compliance

[![Tests](https://github.com/django-mvp/django-mvp-compliance/actions/workflows/tests.yml/badge.svg)](https://github.com/django-mvp/django-mvp-compliance/actions/workflows/tests.yml)
[![Build](https://github.com/django-mvp/django-mvp-compliance/actions/workflows/build.yml/badge.svg)](https://github.com/django-mvp/django-mvp-compliance/actions/workflows/build.yml)
[![Publish](https://github.com/django-mvp/django-mvp-compliance/actions/workflows/publish.yml/badge.svg)](https://github.com/django-mvp/django-mvp-compliance/actions/workflows/publish.yml)
[![Coverage](https://codecov.io/gh/django-mvp/django-mvp-compliance/graph/badge.svg)](https://codecov.io/gh/django-mvp/django-mvp-compliance)
[![PyPI](https://img.shields.io/pypi/v/django-mvp-compliance)](https://pypi.org/project/django-mvp-compliance/)
[![Development status](https://img.shields.io/pypi/status/django-mvp-compliance)](https://pypi.org/project/django-mvp-compliance/)
[![Python](https://img.shields.io/pypi/pyversions/django-mvp-compliance)](https://pypi.org/project/django-mvp-compliance/)
[![Django](https://img.shields.io/pypi/djversions/django-mvp-compliance)](https://pypi.org/project/django-mvp-compliance/)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![Licence](https://img.shields.io/github/license/django-mvp/django-mvp-compliance)](https://github.com/django-mvp/django-mvp-compliance/blob/main/LICENSE)

Legal documents and consent records for django-mvp projects, managed from the database rather than the repository.

Privacy policies, terms, user agreements and cookie notices for
[django-mvp](https://github.com/django-mvp/django-mvp) projects — written and
published from the database, with a record of who accepted which version and
when.

This package is not usable on its own. It renders on the django-mvp app shell
(DaisyUI 5 + Tailwind CSS v4 + django-cotton) and expects it.

> **Status: early development.** `Document` and `Version` — versioned legal
> text, authored in Markdown and published with an immutable record — are
> built, and both are registered in the Django admin for writing,
> previewing and publishing them, behind a confirmation step and a
> permission of its own. So is `Acceptance` — recording who accepted which
> version, and when. `mvp_compliance.records.produce(subject)` assembles
> everything the package holds about one person into a single answer, and
> the admin's **Everything held about a person** page is what calls it,
> behind a permission of its own that nobody holds by default. Documents
> are served as pages, a person sees what they agreed to in the account
> area, and a site can ask a signed-in person to agree and stop them until
> they do. A version can be locked for translation and translated into each
> language the site offers, and the version's own wording still governs.

## Why

A legal document has a lifecycle that source control serves badly. It gets
reworded on advice, it acquires a new clause, and the day it changes you need
two things at once: the new text in front of users, and proof of what the old
text said to everyone who agreed to it. Keeping policies in templates means a
deployment for every wording change and a `git log` as the only evidence trail.

So the documents live in the database. They are written in Markdown, published
as ordinary pages on your site, and a published version never changes again —
a correction is a new version, and the acceptance record points at the exact
version a person saw.

## Scope & philosophy

**What it is**

- A store for versioned legal documents, authored in Markdown and rendered as
  pages in your site's shell.
- A record of consent: which user accepted which version of which document, and
  at what time.
- Notices, documents such as an impressum that are published to be read and never
  accepted: a notice has a page like any other document, is never outstanding, and
  refuses an acceptance.
- Enforcement, so a signed-in user who has not accepted the current version of an
  enforced document is sent to the page that asks, from any address on the site,
  by one middleware. Each document is enforced or not, and a project that does
  not add the middleware sends nobody anywhere.
- Translations of a version, written and put live in the admin, with the version's own
  wording governing.
- A document's page served in the reader's own language where a translation is live, with a
  notice that it is a translation and a link to the original at the same address.
- A page in the account area where a signed-in person sees each document they
  agreed to, the versions they accepted and the day they accepted each.
- A page that asks a signed-in person to agree to every document outstanding for
  them, records the agreement, and sends them on.

**Planned:** cookie consent, gathered and recorded alongside everything else.

Each version has one canonical text, and that is the text an acceptance points
at. Translations exist so people can read a document in their own language, and
carry the usual notice that the canonical version governs. Adding a translation
later does not create a new version for everyone who already accepted.

**What it deliberately is not**

- **It does not make you compliant.** It provides the mechanics. Whether your
  policies say the right things, whether you have a lawful basis, and whether
  you honour what you promise are yours and your lawyers' to answer.
- **It does not find a person's data for you.** The project declares each kind
  of record it holds about a person, because only the project knows where that
  data is. The package copies or deletes only what is declared, plus the
  account itself, and it keeps the documents a person agreed to as evidence.
- **It is not a CMS.** The documents it manages are the legal ones. Nothing
  here is aimed at general page content.

**When it cannot be recorded, it did not happen**

This is the principle that settles the close calls. Someone who clicks "I
accept" and whose acceptance fails to save has not accepted: they see the page
again rather than continuing with nothing behind them. A check that cannot
reach the data telling it whether someone has accepted does not assume they
have.

Letting a person through and reconciling afterwards is the other available
answer, and it is the wrong one here. A gap in enforcement is a gap. A person
using the site with no record of what they agreed to is the thing this package
exists to prevent.

**The record is evidence, and evidence outlives convenience**

A published version never changes, and an acceptance is never edited or
deleted, because both are records of something that happened. A typo in a
published policy is corrected by publishing another version. A person who
asks for their data to be deleted still leaves their acceptances behind: they
are the evidence of what that person agreed to, and a dispute can arrive after
the account has gone.

The HTML a reader was served is stored at publication and served from then on.
Rendering the Markdown again later could produce something different after a
library upgrade or a change to the sanitiser, which would quietly change what
the record says a person was shown.

**It holds as little about a person as it can**

Everything stored about a person is personal data, so each field has to earn
its place, and anything optional is off until the project switches it on. An IP
address on an acceptance is the usual example: it strengthens the evidence, and
whether to keep it is the project's decision.

The standing directions this package steers by are in [GOALS.md](https://github.com/django-mvp/django-mvp-compliance/blob/main/GOALS.md).

## Contents

- [Why](#why)
- [Scope & philosophy](#scope--philosophy)
- [Requirements](#requirements)
- [Installation](#installation)
- [Models](#models)
- [Writing and publishing a version](#writing-and-publishing-a-version)
- [Declaring what the project holds about a person](#declaring-what-the-project-holds-about-a-person)
- [Documentation](#documentation)
- [Prior art](#prior-art)
- [Contributing](#contributing)
- [Changelog](#changelog)
- [Licence](#licence)

## Requirements

- Python 3.12 or later.
- Django 5.2, 6.0 or 6.1.
- [django-mvp](https://github.com/django-mvp/django-mvp), in the range
  [`pyproject.toml`](https://github.com/django-mvp/django-mvp-compliance/blob/main/pyproject.toml)
  declares, which the pages and the email to the site's users render in.

The CI matrix is the authoritative statement of what is supported.

## Installation

Install it from PyPI, with the `personal-data` extra when you will offer a person a copy of
their data or deletion of their account:

```bash
pip install django-mvp-compliance
pip install "django-mvp-compliance[personal-data]"
```

Set up django-mvp first, following [its installation
guide](https://github.com/django-mvp/django-mvp). The pages draw with its layout, so
`mvp_layout` has to be in `INSTALLED_APPS` as well: without it the first document page raises
`TemplateDoesNotExist: cotton/layout/toggle.html`. Then add this package and create its tables:

```python
# settings.py
INSTALLED_APPS = [
    # ... django-mvp and its apps, including "mvp_layout" ...
    "mvp_compliance",
]
```

```bash
python manage.py migrate
```

Mount the package's addresses, which serve the documents as pages. The account area's own
pages (the list of what a person agreed to, their data, deleting their account) need
django-mvp's addresses mounted too:

```python
# urls.py
urlpatterns = [
    path("legal/", include("mvp_compliance.urls")),
    path("", include("mvp.urls")),
]
```

Every setting and every system check is listed in
[docs/reference/settings.md](https://github.com/django-mvp/django-mvp-compliance/blob/main/docs/reference/settings.md).

### Stopping a person who has not agreed

To stop a signed-in person who has not accepted an enforced document from using the
site, list the middleware after `AuthenticationMiddleware`. This step is optional: a project
that does not add the middleware sends nobody anywhere.

```python
# settings.py
MIDDLEWARE = [
    # ... SessionMiddleware, then AuthenticationMiddleware ...
    "mvp_compliance.middleware.AgreementMiddleware",
]
```

Nothing is checked until it is listed. A project keeps its own pages reachable for a
person who has not agreed yet by listing them:

```python
# settings.py
MVP_COMPLIANCE_AGREEMENT_EXEMPT_URLS = ["/help/", "/contact/"]  # empty by default
```

An entry covers itself and every address beneath it, a path segment at a time: `/help/`
covers `/help/faq/` and not `/helpful/`. An entry of `/` covers every address, which
switches the check off for everybody.

Accounts that should never be stopped are named by the value they sign in with, or
given the `mvp_compliance.skip_agreement` permission, which can be granted to a group
with no deploy:

```python
# settings.py
MVP_COMPLIANCE_AGREEMENT_EXEMPT_USERS = ["monitoring"]  # empty by default
```

Name only accounts whose sign-in value the holder cannot change, and remove a name
when its account is removed.

A person found to have nothing outstanding is not asked about again for sixty seconds,
so that an ordinary request costs nothing extra. A project can shorten or lengthen that,
or set it to `0` to check every request:

```python
# settings.py
MVP_COMPLIANCE_AGREEMENT_CHECK_INTERVAL = 60  # seconds, the default
```

See
[docs/enforcement.md](https://github.com/django-mvp/django-mvp-compliance/blob/main/docs/enforcement.md)
for what stays reachable, what a form submission and a request for part of a page
receive, the delay, and the system checks that report a middleware that cannot work.

## Models

A **document** is a named legal text with a lasting identity, such as a privacy policy. It holds
no wording of its own: every word lives in one of its **versions**, each a draft until it is
published, then in force until the next one replaces it, then kept as it was. An
**acceptance** records that one person accepted one published version at one moment. A
published version is never changed and an acceptance is never edited or deleted. See
[docs/models.md](https://github.com/django-mvp/django-mvp-compliance/blob/main/docs/models.md).

## Writing and publishing a version

Versions are written, previewed, locked for translation and published in the Django admin, each
step behind a permission, and publishing behind a confirmation page of its own. A next version
starts from the wording of the version in force. Saving one that says exactly what the version in
force says is allowed, and locking or publishing it is refused. See
[docs/authoring.md](https://github.com/django-mvp/django-mvp-compliance/blob/main/docs/authoring.md).

## Declaring what the project holds about a person

A project lists, in a setting, the kinds of record it keeps about a person. Each entry is a
dotted path to a subclass of `PersonalData`, which names a model, its fields and whose rows
belong to the person:

```python
# settings.py
MVP_COMPLIANCE_PERSONAL_DATA = [
    "accounts.personal_data.Profile",
    "datasets.personal_data.Datasets",
]  # absent by default, so nothing of this exists until it is set
```

The feature asks a person to confirm who they are with django-allauth, which is an optional
extra: install `django-mvp-compliance[personal-data]`, add `allauth` and `allauth.account` to
`INSTALLED_APPS`, `allauth.account.middleware.AccountMiddleware` to `MIDDLEWARE` and
`path("accounts/", include("allauth.urls"))` to your URLs, or the page cannot ask a person to
confirm who they are.
`manage.py check` reports a declaration that cannot work. Once it is set, the account area has a
**Your data** page where a signed-in person, after confirming who they are, downloads one `.zip`
holding a readable page, the same records as `data.json` and their files. The copy holds only
the kinds the person has records of. See
[docs/how-to/declare-what-the-project-holds-about-a-person.md](https://github.com/django-mvp/django-mvp-compliance/blob/main/docs/how-to/declare-what-the-project-holds-about-a-person.md).

### A person deletes their account

When every declared kind says how its records are deleted, with `erasure = PersonalData.DELETE`,
`erasure = PersonalData.WITH_ACCOUNT` or its own `erase(user)`, the account area also has a
**Delete account** page. The person confirms who they are, lists what will be deleted and what is
kept, types their email address, and the package runs each kind's deletion and then removes the
account, in one transaction. If any step fails nothing is deleted. While any kind says nothing,
the page and its menu entry do not exist. See
[docs/how-to/delete-an-account.md](https://github.com/django-mvp/django-mvp-compliance/blob/main/docs/how-to/delete-an-account.md).

## Documentation

- [docs/how-to/use-the-demo.md](https://github.com/django-mvp/django-mvp-compliance/blob/main/docs/how-to/use-the-demo.md) — running the demo project, which serves
  these pages, and the accounts and documents it is seeded with.
- [docs/models.md](https://github.com/django-mvp/django-mvp-compliance/blob/main/docs/models.md) — documents, versions, publishing, and what a published
  version guarantees.
- [docs/reference/settings.md](https://github.com/django-mvp/django-mvp-compliance/blob/main/docs/reference/settings.md) — every setting with its default, and every system check.
- [docs/enforcement.md](https://github.com/django-mvp/django-mvp-compliance/blob/main/docs/enforcement.md) — switching the check on for the whole site: where the
  middleware goes, what stays reachable and how to add to it, form submissions and requests
  for part of a page, the delay, and the system checks.
- [docs/pages.md](https://github.com/django-mvp/django-mvp-compliance/blob/main/docs/pages.md) — serving a document as a page of your site: mounting the
  addresses, linking to a document, what a visitor sees, comparing two versions of
  a document, the page that asks a person to agree, and the page where a signed-in person sees
  what they agreed to.
- [docs/announcing.md](https://github.com/django-mvp/django-mvp-compliance/blob/main/docs/announcing.md) — the signal sent when a version is published, what it
  carries, what happens when a receiver fails, and the two ready-made emails to send from it.
- [docs/authoring.md](https://github.com/django-mvp/django-mvp-compliance/blob/main/docs/authoring.md) — the admin surface: the editor and what it offers,
  the form, and reading a version back the way the public will see it.
- [docs/disclosure.md](https://github.com/django-mvp/django-mvp-compliance/blob/main/docs/disclosure.md) — producing everything held about a person: the
  page, its permission, and what the answer contains.
- [docs/how-to/declare-what-the-project-holds-about-a-person.md](https://github.com/django-mvp/django-mvp-compliance/blob/main/docs/how-to/declare-what-the-project-holds-about-a-person.md) — declaring the kinds of record the project holds
  about a person: writing a kind, what a value becomes, a kind with one record, data that is
  not one queryset, the allauth requirement and the system checks.
- [docs/how-to/delete-an-account.md](https://github.com/django-mvp/django-mvp-compliance/blob/main/docs/how-to/delete-an-account.md) — letting a person delete their account: saying how each
  kind is deleted, files, what the person sees, what is kept and what happens when a deletion fails.
- [docs/adr](https://github.com/django-mvp/django-mvp-compliance/tree/main/docs/adr) — the decisions behind the design, and why the alternatives were not
  taken.

## Prior art

`django-termsandconditions` and `django-tos` both store terms in the database
and track acceptance, and `django-cookie-consent` handles cookie categories and
script gating well. If you want any of those problems solved on their own, use
them. The reasoning behind building anyway, and what does and does not overlap,
is in [docs/brainstorm.md](https://github.com/django-mvp/django-mvp-compliance/blob/main/docs/brainstorm.md).

## Contributing

Changes follow [CONSTITUTION.md](https://github.com/django-mvp/django-mvp-compliance/blob/main/CONSTITUTION.md), the
[testing standards](https://github.com/django-mvp/django-mvp-compliance/blob/main/docs/contributing/standards/testing.md), the
[code documentation standards](https://github.com/django-mvp/django-mvp-compliance/blob/main/docs/contributing/standards/code-documentation.md) and the
[Django standards](https://github.com/django-mvp/django-mvp-compliance/blob/main/docs/contributing/standards/django.md).

## Changelog

See [CHANGELOG.md](https://github.com/django-mvp/django-mvp-compliance/blob/main/CHANGELOG.md).

## Licence

MIT. See [LICENSE](https://github.com/django-mvp/django-mvp-compliance/blob/main/LICENSE).
