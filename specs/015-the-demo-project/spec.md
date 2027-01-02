# FS-015: The demo project

**Serves**: G5 (The pages look and behave like the rest of the site without the project writing templates)

The repository holds a demonstration project, `demo/`, for looking at the package in a browser while it is built, and for anyone weighing it up to see every page in every state it can be in. It is never deployed: it runs on the project's development server from `manage.py`, which points at `demo.settings`. Its pages are the package's own documentation, built from `docs/` by `build_docs` and served as the site's main app, so the documentation is read where the pages it describes are tried. `seed_demo` fills it with an account for each role that works in the admin, documents with versions in every state, people at every stage of agreeing, translations, and uploads for the copy of a person's data; signing in as the right account reaches each state, and the two failures a person can meet are reached through accounts the demo's own code refuses. The demo installs the package as a host project would: it lists the site-wide check, declares four documents and two kinds of personal data, records the connecting address, sends the new-version email from a receiver of its own, and writes no template for the package, so every page is seen as a project gets it. It is not part of the package anyone installs and is never translated.

## User stories

### US-1 — A contributor runs the demo on the project's development server — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a checkout after `uv sync`, **When** `manage.py migrate`, `seed_demo`, `build_docs` and `runserver` are run in that order, **Then** the demo answers on the project's development server and its home page is the documentation.
2. **Given** the demo's settings, **When** `manage.py check` runs, **Then** it reports no issues.
3. **Given** the demo reached over the network by a host name and over plain HTTP, **When** a person signs in and submits a form, **Then** the request is accepted: any host is allowed, and neither the session nor the CSRF cookie is marked `Secure`.
4. **Given** a run of the demo, **When** it stores data, **Then** the database is the SQLite file `demo.sqlite3` and uploaded files go under `demo_media/`, both left out of version control.

### US-2 — Someone evaluating the package reads its documentation as the demo's pages — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** `build_docs` has been run, **When** any address no other part of the demo claims is opened, **Then** the matching page of `docs/` is served, with the documentation's contents as the sidebar on every page that belongs to no other app.
2. **Given** a page under `docs/` is edited, **When** `build_docs` runs again and the page is reloaded, **Then** the edit is shown.
3. **Given** any page of the demo, **When** its navigation is read, **Then** it has a "Legal documents" entry leading to the privacy policy's page, added the way a host project adds an entry of its own.

### US-3 — A contributor signs in as each role that works in the admin — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a seeded demo, **When** a contributor signs in to any seeded account with the password `password`, by its email address or by the part of it before the `@` (`leaving.nameless`, which has no email address, by that username only), **Then** they are signed in.
2. **Given** `editor.user@example.com`, once it has agreed to what the site asks (US-6 scenario 5), **When** it works in the admin, **Then** it can write, preview and discard versions and cannot publish; `publisher.user@example.com` can do the same and publish.
3. **Given** `translator.user@example.com`, **When** it works in the admin, **Then** it can write translations and put them live, and can only read versions.
4. **Given** `disclosure.user@example.com`, **When** it opens the admin, **Then** it can produce what is held about a person and do nothing else in the package; `staff.user@example.com`, once it has agreed to what the site asks (US-6 scenario 5), reaches the admin and nothing in the package; `super.user@example.com` can do everything; `regular.user@example.com` cannot reach the admin.

### US-4 — Someone evaluating the package finds a document in every state — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** the demo's settings, **When** `migrate` runs, **Then** the four documents they declare, the privacy policy, the terms of use, the impressum and the accessibility statement, exist with no version before anything is seeded.
2. **Given** a seeded demo, **When** a visitor opens `legal/<slug>/` for each seeded document, **Then** every document with a version in force is shown, and the cookie policy, which has only a draft, and acceptable use, which has no versions, are not found.
3. **Given** a seeded demo, **When** the documents are looked at, **Then** there is a document with a superseded version (the privacy policy), one published from code with nobody named (the terms of use), one whose next version is locked for translation (the terms of use), one published by an account since removed (house rules), one that is not enforced (house rules), notices (the impressum, the accessibility statement, reworded twice, and the open source licences, two versions of about 15,000 words changed throughout), one agreed to and later made a notice (delivery information), one with a long name and five versions over three years (the community guidelines), and one with forty versions since 2013 (the membership terms).
4. **Given** a seeded demo, **When** the translations are looked at, **Then** the privacy policy in force has a German translation corrected once and no French one, the terms of use's pending version has a German translation live and a French one in draft, and the impressum has a German translation and a Spanish one in a language the site no longer offers.

### US-5 — Someone evaluating the package signs in as a person at each stage of agreeing — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a seeded demo, **When** each account below opens the account area's list of what they agreed to, **Then** it shows: nothing for `regular.user`; the privacy policy twice and the terms once, the version in force of each among them, for `acceptor.user`; one version of one document for `newcomer.user`; the privacy policy from before it was reworded for `returning.user`; a long history across four documents for `longstanding.user`, whose acceptance of delivery information, since made a notice, is not listed; forty-nine acceptances, forty of them of the membership terms, for `veteran.user`.
2. **Given** a seeded demo, **When** each account below opens the page that asks, **Then** it is asked about: one required document agreed to before, with its summary of what changed (`one-document.user`); one required document four versions behind, with the summaries of the three since that have one, newest first (`behind.user`); two required documents, one with a long name (`longstanding.user`); five documents, four required and one optional (`regular.user`); one required document and one optional, and agreeing to the first sends it on (`optional.user`); only an optional document, which the page offers and lets it go past (`optional-only.user`); early versions of two documents, so the page offers a comparison for those two only (`lapsed.user`); nothing, so it is sent straight on (`veteran.user`).
3. **Given** a seeded demo, **When** a member of staff produces what is held about `departed.user@example.com` by the subject `seed_demo` prints, **Then** the privacy policy's acceptances are found though the account is gone.
4. **Given** the acceptances seeded for the accounts in scenario 1, **When** they are read, **Then** each holds the address `198.51.100.24`, because the demo records the connecting address.

### US-6 — A contributor is stopped by the site-wide check, and sees the accounts it lets past — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** the demo lists `AgreementMiddleware`, **When** a signed-in account with an enforced document outstanding requests any page, **Then** it is sent to the page that asks, and sent back where it was going once it has agreed.
2. **Given** `monitoring.user@example.com`, named in `MVP_COMPLIANCE_AGREEMENT_EXEMPT_USERS`, **When** it requests any page, **Then** it is never stopped, and agreeing to a document records an acceptance like anybody else's.
3. **Given** `support.user@example.com`, in the "Support" group that holds `skip_agreement`, **When** it requests any page, **Then** it is never stopped; once the permission is taken from the group in the admin, its next request is stopped.
4. **Given** `publisher.user@example.com` and `translator.user@example.com`, also in the "Support" group, and `super.user@example.com`, which holds every permission, **When** they open the admin, **Then** they reach it without first agreeing to what the site publishes.
5. **Given** `editor.user@example.com` and `staff.user@example.com`, which have agreed to nothing and are not in the group, **When** they open the admin, **Then** they are first sent to the page that asks, and reach the admin once they have agreed to what is required.

### US-7 — A contributor sees what a person is shown when something fails — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** `unrecorded.user@example.com`, with two required documents outstanding, **When** it agrees and submits the page that asks, **Then** the demo's own view refuses to store the acceptances, and the page is drawn again saying the agreement was not recorded, with nothing stored.
2. **Given** `undeleted.user@example.com`, **When** it confirms on "Delete account", **Then** the demo refuses to delete its uploads, nothing is deleted, it stays signed in, and the page says the account could not be deleted.

### US-8 — A contributor tries a person's own pages in the account area — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a signed-in account, **When** it opens the account area from the user menu, **Then** the "Privacy" group lists "Documents you agreed to", "Your data" and "Delete account".
2. **Given** `veteran.user@example.com` or `regular.user@example.com`, **When** it confirms its password on "Your data" and downloads a copy, **Then** the copy holds its profile and the files it uploaded; `veteran.user`'s include two files of the same name and an upload with no file.
3. **Given** `leaving.user@example.com`, **When** it deletes its account, **Then** the account, its profile and its upload are deleted; `leaving.nameless@example.com`, which has no email address, is asked to type its username instead.
4. **Given** either account has been deleted, **When** `seed_demo` runs again, **Then** it is created afresh with an upload and every document in force accepted, so the site-wide check never stops it on its way to "Delete account".

### US-9 — A contributor reads the email the site's users get about a new version — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a seeded demo, **When** a new version of a document is published in the admin, **Then** the demo's receiver renders the package's new-version email and sends it, in `bcc`, to everyone who agreed to an earlier version of that document, and by default it is printed on the development server's console.
2. **Given** `EMAIL_BACKEND` set to Django's SMTP backend, with `EMAIL_HOST` and `EMAIL_PORT`, in the environment, **When** a version is published, **Then** the email goes to that server, such as a mail catcher.
3. **Given** `seed_demo` has run, **When** the email's links are read, **Then** they carry the site's domain it set: the development server's local address, unless `DEMO_SITE_DOMAIN` named another when it ran.

### US-10 — A contributor seeds the demo again — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a seeded demo, **When** `seed_demo` runs again, **Then** it completes, and the accounts for each role (US-3), `monitoring.user` and `support.user` have their password, staff flags and package permissions set again, and the "Support" group its permission and members.
2. **Given** a seeded demo, **When** `seed_demo` runs again, **Then** a document that already has versions is left as it is, and so are the acceptances, the uploads and the translations once any exist, so a version published in the admin stays.
3. **Given** a seeded demo, **When** `seed_demo` runs again, **Then** `leaving.user` and `leaving.nameless` are deleted the way the page deletes an account and created afresh, and the acceptances in `ASKED`, those of `one-document.user`, `optional.user`, `optional-only.user`, `behind.user`, `disclosure.user`, `lapsed.user` and `unrecorded.user`, are recorded again, which leaves one record for each version.

## Behaviour

### Running it

`manage.py` sets `DJANGO_SETTINGS_MODULE` to `demo.settings`. The commands are `uv sync`, `uv run python manage.py migrate`, `seed_demo`, `build_docs`, and `runserver` for the project's development server. `migrate` creates the documents `MVP_COMPLIANCE_DOCUMENTS` declares (FS-001). The settings are for a demonstration only: `DEBUG` on, `ALLOWED_HOSTS = ["*"]`, `SESSION_COOKIE_SECURE` and `CSRF_COOKIE_SECURE` off because the development server speaks plain HTTP, a fixed insecure `SECRET_KEY`, SQLite in `demo.sqlite3`, and uploads under `demo_media/`. The user model is `demo.users.User`, Django's user with django-mvp's preferences. Sign-in is allauth's, drawn in the shell by django-mvp-accounts, which is listed ahead of allauth and django-mvp so its templates win, and accepts an email address or a username. The demo's own dependencies (django-allauth, django-mvp-accounts, django-mvp-sphinx, Sphinx, myst-parser) sit in the development dependency group, and the source distribution holds only `mvp_compliance/`, the README and the licence, so the demo never reaches anyone who installs the package.

### The pages and the navigation

`demo/urls.py` mounts the admin at `admin/`, the demo's own agreement view at `legal/agree/` ahead of the package's include, the package's addresses under `legal/`, allauth under `accounts/`, django-mvp's account area, and last, at the root, the documentation app from `demo/mounted.py`, a django-mvp-sphinx `DocumentationApp` reading the JSON build in `docs/_build/json` from the source in `docs/`. It is the site's main app, so its contents are the sidebar on every page that belongs to no other app, and it answers every address nothing above claims. `build_docs` is django-mvp-sphinx's command: it runs a Sphinx build of every documentation app that names its source, in a process of its own. `demo/menus.py` adds "Legal documents", leading to the privacy policy, to the documentation's menu rather than `AppMenu`, because the documentation is the main app. `FLEX_MENUS` names django-mvp-sphinx's sidebar renderer and django-mvp's dock renderer, and `MVP_CONFIG` gives the shell the title "django-mvp-compliance".

### What the demo installs

The demo is configured as a host project would be: `AgreementMiddleware` in `MIDDLEWARE` (FS-008); `MVP_COMPLIANCE_DOCUMENTS` declaring the privacy policy, the terms of use, the impressum and the accessibility statement (FS-001); `MVP_COMPLIANCE_RECORD_IP_ADDRESS` on, so an acceptance made from a request holds the connecting address, though the package's own default is off (FS-007); `MVP_COMPLIANCE_AGREEMENT_EXEMPT_USERS` naming `monitoring.user` (FS-008); `MVP_COMPLIANCE_PERSONAL_DATA` declaring `demo.personal_data.Profile`, the account itself, always one record and deleted with the account, and `demo.personal_data.Uploads`, the `demo.models.Upload` rows a person owns, with title, licence, date and file, deleted with their files once the deletion commits (FS-011, FS-012, FS-013); `LOGIN_URL = "account_login"`; `SITE_ID = 1`; and `LANGUAGES` of English, German and French for translations (FS-003). It writes no template for the package.

### Seeding

`seed_demo` makes the accounts in `ACCOUNTS` with `make_account`, whose username is the part of the email address before the `@` and whose password is `password`, then the "Support" group holding `skip_agreement` with `support.user`, `publisher.user` and `translator.user` in it. It makes each document with `make_document`, publishing each version on its own day by running the publication as though it were that day (`on`), then the translations, the acceptances for the accounts in `ACCEPTORS`, those in `ASKED`, the uploads in `UPLOADS`, and the accounts for deleting (`make_leaving`). Last it makes delivery information a notice, after its acceptance has been recorded because an acceptance of a notice is refused, and turns `enforced` off on house rules. The site's domain is set from `DEMO_SITE_DOMAIN`, or the development server's local address.

It can be run again: an account is created or updated; a document that already has versions, and the acceptances, uploads and translations once any exist, are left alone, because publishing is one way and an acceptance cannot be edited or deleted, so a second run cannot rewrite them; the acceptances in `ASKED` are recorded again, which leaves one record each. The accounts for deleting, `leaving.user`, `leaving.nameless` (no email address) and `undeleted.user`, are made afresh on every run, each with an upload and every document in force accepted; a `leaving.user` or `leaving.nameless` left over from an earlier run is deleted with `delete_account()` first, so its file goes too and its acceptances outlive it, while `undeleted.user` is kept and given a new upload. `departed.user` accepts every published version of the privacy policy and is then removed, and the command prints the subject to produce its records by. `departed-publisher.user` publishes house rules and is then removed.

### The failures

`demo.views.DemoAgreementView` is the package's `AgreementView` with `record_agreed()` overridden to raise `DatabaseError` for `unrecorded.user@example.com`, and the package's otherwise; it is mounted at `legal/agree/`, ahead of the package's include, which is the way FS-008 describes for a project's own view. `demo.personal_data.Uploads.erase()` raises `DatabaseError` for `undeleted.user@example.com`, so "Delete account" rolls everything back for that account.

### The email

`demo.apps.DemoConfig.ready()` connects `demo.receivers.tell_the_users` to `version_published`. It sends `VersionEmails.new_version()`'s subject, text and HTML (FS-006) in one message, `bcc` to `recipients_for(version)`, every account with an email address that agreed to an earlier version of the document, and sends nothing when there is nobody. `EMAIL_BACKEND` is Django's console backend unless the environment names another, with `EMAIL_HOST` and `EMAIL_PORT` read from the environment too, and `DEFAULT_FROM_EMAIL` is `legal@example.com`.

### Never translated

The demo uses plain strings, and `makemessages` is run with `--ignore demo` (`CONSTITUTION.md`, Article VIII). Its `LANGUAGES` setting exists for the translation admin.

## Decisions

- **The demo is never deployed**, so its settings are chosen for a browser on the development server, not for safety.
- **Its pages are the package's documentation**, so the documentation is read beside the pages it describes.
- **Every state is reached by signing in as someone**, and a failure through an account the demo's own code refuses, never by breaking the database.
- **Seeding never rewrites what is published or recorded**: a second run leaves documents with versions, acceptances, uploads and translations alone, because publishing is one way and an acceptance cannot be changed.
- **The demo records the connecting address**, to show that state, though the package's default is off.
- **The demo writes no template for the package**, so every page is seen as a project gets it.
- **The demo is never translated and never shipped**.

## Out of scope

- What each page the demo shows does: FS-001 to FS-014, each for its own page or rule.
- The documentation's content: `docs/`, each page under the specification it describes.
- Testing the package: the test suite under `tests/`, with its own settings and URL configurations.
- Deploying a project that uses the package: not part of the package.

## Code

- `manage.py`, `demo/wsgi.py`
- `demo/settings.py` (`INSTALLED_APPS`, `MIDDLEWARE` with `mvp_compliance.middleware.AgreementMiddleware`, `AUTH_USER_MODEL`, `ALLOWED_HOSTS`, `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`, `MVP_COMPLIANCE_DOCUMENTS`, `MVP_COMPLIANCE_RECORD_IP_ADDRESS`, `MVP_COMPLIANCE_AGREEMENT_EXEMPT_USERS`, `MVP_COMPLIANCE_PERSONAL_DATA`, `FLEX_MENUS`, `MVP_CONFIG`, `LOGIN_URL`, `LOGIN_REDIRECT_URL`, `ACCOUNT_LOGIN_METHODS`, `AUTHENTICATION_BACKENDS`, `SITE_ID`, `EMAIL_BACKEND`, `EMAIL_HOST`, `EMAIL_PORT`, `DEFAULT_FROM_EMAIL`, `MEDIA_ROOT`, `LANGUAGES`)
- `demo/urls.py`, `demo/mounted.py` (`docs`, a django-mvp-sphinx `DocumentationApp`), `demo/menus.py`
- `demo/views.py` (`DemoAgreementView`, `DemoAgreementView.record_agreed`)
- `demo/apps.py` (`DemoConfig.ready`), `demo/receivers.py` (`recipients_for`, `tell_the_users`)
- `demo/models.py` (`Upload`, `Upload.Licence`), `demo/migrations/0001_upload.py`, `demo/personal_data.py` (`Profile`, `Uploads`, `Uploads.erase`), `demo/users/models.py` (`User`), `demo/users/migrations/0001_initial.py`
- `demo/management/commands/seed_demo.py` (`Command` with `handle`, `make_site`, `make_translations`, `make_support_group`, `make_departed_publisher_document`, `make_acceptances`, `make_asked`, `make_uploads`, `make_leaving`, `request`, `make_account`, `make_document`; `on`, `numbers`, `licences`; `PASSWORD`, `ACCOUNTS`, `SUPPORT_GROUP`, `ACCEPTORS`, `ASKED`, `UPLOADS`, `LEAVING`, `LEAVING_NAMELESS`, `UNDELETED`, `DEPARTED`, `DEPARTED_PUBLISHER`, `SLUGS`)
- `build_docs`, the management command of django-mvp-sphinx (`mvp_sphinx`)
- `pyproject.toml` (the `dev` dependency group, `[tool.hatch.build.targets.sdist]`, the per-file lint settings for `demo/*`), `.gitignore`
- Docs: `docs/how-to/use-the-demo.md`, `docs/index.md`, `README.md` (documentation list), `AGENTS.md` (Stack & commands), `CONSTITUTION.md` (Article VIII)
