# FS-006: Announcing a publication

**Serves**: G1 (A legal document is reworded and published without touching the repository or waiting for a deploy), G3 (A user who has not accepted the current version is asked to before they continue)

When a version is published, the package announces it with the `version_published` signal, and the host project decides what happens: an email, a message in a chat channel, an entry in its own audit trail, or nothing. The signal is sent once for each publication that succeeds, only after it has committed, and never for one that was refused or rolled back. It carries the version now in force, the account that published it, and the version it replaced. A receiver that fails is logged and cannot undo or hide the publication, and the receivers after it still run. The package never sends anything itself. Beside the signal it ships two ready-made emails, each rendered from the values the signal carries and handed back for the project to send: a plain-text email for the people running the site, saying which document, which version, who published it, when, and what it replaced, with a link to the version in the admin; and an email for the people who use the site, in plain text and HTML on django-mvp's email layout, saying which document changed and from when, with the summary of what changed and links to the document's page and to the comparison with the version it replaced, and naming nobody who published it. A project replaces the wording of either by putting a template of the same name in its own templates. Who published a version, and how it is kept, is FS-001. The signals sent when a version is locked for translation, returned to draft, or a translation is put live are FS-003's.

## User stories

### US-1 — A developer hears about every publication — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a receiver connected to `version_published`, **When** a draft is published, **Then** the receiver runs exactly once.
2. **Given** that receiver, **When** it runs, **Then** it receives the version published, the account that published it, and the version it replaced, already superseded, with the `Version` class as sender.
3. **Given** a document with no version in force, **When** its first version is published, **Then** the receiver is told that no version was replaced.
4. **Given** a version published from code with nobody named, **When** the receiver runs, **Then** it receives `None` as the publisher.
5. **Given** a version that publishing refuses (already published, empty once rendered, or saying exactly what the version in force says), **When** publishing is attempted, **Then** the receiver does not run.
6. **Given** a publication inside a transaction that is later rolled back, **When** the transaction ends, **Then** the receiver has not run.
7. **Given** a publication inside a transaction that commits, **When** the receiver runs, **Then** the version it is handed is already in force, any query the receiver makes sees it that way, and nothing is announced before the outermost transaction commits.
8. **Given** two receivers where the first raises an error, **When** a draft is published, **Then** the version is in force, the error is logged on the `django.dispatch` logger, and the second receiver still runs.
9. **Given** a receiver that publishes another version itself, **When** it runs, **Then** that publication is announced in the usual way, and the first announcement is unaffected.
10. **Given** two documents published in one transaction, **When** it commits, **Then** each is announced once.
11. **Given** a notice, **When** a version of it is published, **Then** it is announced as any other document's is.
12. **Given** no receiver connected, **When** a version is published, **Then** publishing behaves exactly as it does with one.

### US-2 — A compliance editor's publication stands when a project's receiver fails — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a receiver that raises an error, **When** a draft is published through the admin, **Then** the version is in force, the person publishing is told it was published, and the error is logged.
2. **Given** a publication the package refuses, **When** it is attempted through the admin, **Then** no success message is shown and nothing is announced.

### US-3 — A developer sends the people running the site a ready-made email — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a publication, **When** `VersionEmails.publication(version, replaced, site_url)` is called with the values the signal carries, **Then** a subject and a plain-text body are returned and nothing is sent.
2. **Given** that email, **When** it is read, **Then** it names the document, the version's number, who published it, when, and which version it replaced.
3. **Given** a document's first publication, **When** the email is rendered, **Then** it says this is the document's first version in force instead of naming a replaced one.
4. **Given** a version with no publisher recorded, **When** the email is rendered, **Then** it says so rather than leaving a blank, and a version whose publisher's account was removed says that.
5. **Given** the site's address supplied by the project, **When** the email is rendered, **Then** it carries a full link to the version's page in the admin.
6. **Given** a project template at the same path as the package's, **When** the email is rendered, **Then** the project's template is used, with no setting required.
7. **Given** a language other than English active when it is rendered, and a catalog for that language, **When** the email is rendered, **Then** it is in that language.
8. **Given** a document's name with a line break or characters that look like markup, **When** the email is rendered, **Then** the subject is a single line and the body carries the name as written, with nothing escaped for HTML.

### US-4 — A developer sends the people who use the site a ready-made email about a new version — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a publication, **When** `VersionEmails.new_version(version, replaced, request=None)` is called, **Then** a subject, a plain-text body and an HTML body are returned and nothing is sent.
2. **Given** a version with a summary, **When** the email is rendered, **Then** both bodies carry it, with its line breaks kept.
3. **Given** a version with no summary, **When** the email is rendered, **Then** neither body has a part about what changed.
4. **Given** a version that replaced another, **When** the email is rendered, **Then** both bodies say which document changed and the date the new version applies from, and link, as full addresses, to the document's page and to the comparison of the replaced version with this one.
5. **Given** a document's first version, **When** the email is rendered, **Then** it says the document is published and from when, links to the document's page and offers no comparison.
6. **Given** any rendering, **When** the HTML body is read, **Then** it is drawn in django-mvp's email layout, with the site's name, logo and colours.
7. **Given** a version with a publisher, **When** the email is rendered, **Then** it names nobody who published it.
8. **Given** a document's name with a line break or characters that look like markup, **When** the email is rendered, **Then** the subject is one line, the plain-text body carries the name as written, and the HTML body escapes it.
9. **Given** project templates at the same paths as the package's, **When** the email is rendered, **Then** the project's templates are used.
10. **Given** a language other than English active when it is rendered, and a catalog for that language, **When** the email is rendered, **Then** the subject and both bodies are in that language.
11. **Given** a request passed to the call, **When** the email is rendered, **Then** its links use that request's scheme and host, and without one they use the domain of the current `Site`.

## Behaviour

### The signal

`mvp_compliance.signals.version_published` is sent by `Version.publish()` (FS-001), the one place a version is published, whether the admin's publish page or a project's own code called it, and whether the version was a draft or pending (FS-003). The send is registered with `transaction.on_commit()` as the last step inside the publishing transaction, after every step that can refuse, so a refusal never registers it and a rollback of that block or any around it discards it. Called with no transaction open, `publish()` commits as it returns and the receivers have run by then. The sender is the `Version` class, and every argument is passed by keyword: `version` (current, with its status, publication time, stored HTML and publisher set), `publisher` (the account, or `None`) and `replaced` (the version it superseded, its status already superseded, or `None`). Nothing about the announcement is stored.

### Failing receivers

The signal is sent with `Signal.send_robust()`, which runs every receiver, logs an error from one at `ERROR` on the `django.dispatch` logger with its traceback, and carries on with the next. The package adds no handler of its own. The publication stands, `publish()` returns normally, and the admin's publish page shows its success message (`VersionAdmin.publish_view`). Receivers run synchronously, in the request that published, after the commit, so slow work belongs on a task queue the receiver only feeds.

### The package sends nothing

The package connects no receiver, sends no email, makes no request and acts on no publication. Who is told, how and when is the host project's decision. The two emails are rendered and returned; choosing recipients and sending is the project's.

### The email for the people running the site

`VersionEmails.publication(version, replaced, site_url)` renders `mvp_compliance/email/version_published_subject.txt` and `version_published_body.txt` with `version`, `replaced` and `admin_url`, which is `site_url` joined to `admin:mvp_compliance_version_change` for the version. The package cannot know the site's address, because a signal carries no request, so the project supplies it. The body names the document, the version's number, `version.publisher_display` (the account, "Account removed" or "Unknown publisher"), the moment of publication, and the number of the version replaced or that this is the document's first version in force. The subject is collapsed to a single line. Both templates are plain text inside `{% autoescape off %}`, so the body is sent as plain text, never as HTML.

### The email for the people who use the site

`VersionEmails.new_version(version, replaced, request=None)` renders `mvp_compliance/email/new_version_subject.txt`, `new_version_message.txt` and `new_version_message.html` with `version`, `replaced`, `document_path` (the document's page, `mvp_compliance:document`) and `comparison_path` (`mvp_compliance:comparison` with `from` and `to` set to the two numbers, or `None` for a document's first version). The HTML body extends `mvp/email/base.html`, django-mvp's email layout, and both bodies turn the paths into full addresses with django-mvp's `email_url` tag: from the request when one is given, otherwise from the current `Site`, which then needs `django.contrib.sites` and `SITE_ID`. The email says the document has changed, or is published, and the date the version applies from (its publication date), gives the summary under "What changed" when there is one, offers "Read it" and, when a version was replaced, a link to compare it with that version. It never names the publisher. The subject is one line, the plain-text body is not escaped, and the HTML body escapes the document's name. The project's pages under `mvp_compliance.urls` must be mounted for the links to resolve.

### Replacing the wording

Each email's templates are found by Django's template loaders, so a template at the same path in a project's own template directories, ahead of the package's, is used instead, with no setting. Every string in the five templates is translatable and renders in the language active at the call. The package ships an English catalog, and nothing in the templates says a site is compliant or names a regulation. What each template receives is listed in `docs/announcing.md`; replacing templates across the package is FS-014.

## Decisions

Full reasoning, rejected alternatives and history: [decisions.md](decisions.md). Research: [research.md](research.md).

- **The signal is about a version**, `version_published`, because publishing happens to a version and a document is published many times.
- **A publication is announced after it commits, and no receiver can undo it** (ADR 0016): `transaction.on_commit()` and `send_robust()`.
- **The package never sends anything itself**; it provides the announcement and emails rendered for the project to send.
- **The email for the people running the site takes the site's address from the project**, rather than from Django's sites framework.
- **The email for the site's users is HTML on django-mvp's email layout and names no publisher**; the one for the people running the site stays plain text.
- **The versions a person published are not part of what the package produces about them** (ADR 0017).

## Out of scope

- Who published a version, how it is kept, frozen and shown when the account is removed: FS-001. The publisher shown in the admin: FS-002.
- `version_pending`, `version_returned_to_draft`, `translation_published` and `translation_returned_to_draft`: FS-003. `personal_data_copied`: FS-012. `account_deleted`: FS-013.
- The document's page and the comparison the user email links to: FS-004 and FS-005.
- Asking a signed-in person to agree to the new version: FS-008.
- Producing what is held about a person, which lists no versions a person published: FS-010.
- Replacing templates across the package and what each receives: FS-014.
- Choosing recipients, queueing and sending mail, and a site-wide picture of where a site stands (roadmap R10, no spec yet): not part of the package.

## Code

- `mvp_compliance/signals.py` (`version_published`)
- `mvp_compliance/models.py` (`Version.publish`, which registers the send; `Version.publisher_display`)
- `mvp_compliance/emails.py` (`VersionEmails.publication`, `SUBJECT_TEMPLATE`, `BODY_TEMPLATE`; `VersionEmails.new_version`, `NEW_VERSION_SUBJECT_TEMPLATE`, `NEW_VERSION_TEXT_TEMPLATE`, `NEW_VERSION_HTML_TEMPLATE`)
- `mvp_compliance/admin.py` (`VersionAdmin.publish_view`)
- Templates: `mvp_compliance/email/version_published_subject.txt`, `version_published_body.txt`, `new_version_subject.txt`, `new_version_message.txt`, `new_version_message.html`; django-mvp's `mvp/email/base.html` and `mvp_email` tag library (`email_url`)
- URL names linked: `admin:mvp_compliance_version_change`, `mvp_compliance:document`, `mvp_compliance:comparison`
- Docs: `docs/announcing.md`, `CONTEXT.md` (**Publisher**), and `docs/adr/0016-a-publication-is-announced-after-it-commits-and-no-receiver-can-undo-it.md`, `0017-the-answer-about-a-person-covers-their-consent.md`
