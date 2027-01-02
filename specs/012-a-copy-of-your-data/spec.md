# FS-012: A person's copy of their data

**Serves**: G9 (A person can ask for a copy of their data, or for it to be deleted, from the account area, and the project decides what happens next), G2 (What a person agreed to can be produced later, exactly as they saw it), G5 (The pages look and behave like the rest of the site without the project writing templates)

A signed-in person opens "Your data" in the account area django-mvp provides, confirms who they are on django-allauth's own page, and downloads one `.zip` file: a page they can open in any browser with nothing installed and no network, the same records in a JSON file for other software, and the files they uploaded. The copy holds each kind of record the project declares about a person (FS-011) that the person has records of, in the order declared, followed by the package's own section, the documents they agreed to with the wording they were shown. It is built while they wait, from what is held at that moment, handed over and kept nowhere. It is complete or not given: if any kind fails, the person gets no download and a plain message, and the project's log names the kind. The page and its menu entry exist only on a site that declares what it holds, so a copy holding only the package's records is never offered as if it were everything. The package records nothing about a copy; it sends a signal each time one is handed over, and the project decides what to keep. The page always acts on the signed-in person, takes nothing from its address that could name anyone, and neither it nor the copy claims to be everything the site holds or names a regulation.

## User stories

### US-1 — A signed-in person opens "Your data" from the account area — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a site that declares what it holds and a signed-in person, **When** they look at the account area's menu, **Then** its "Privacy" heading holds a "Your data" entry, and following it opens the page.
2. **Given** the page, **When** the person opens it, **Then** it says what the download is and offers a button to download a copy; it lists no kinds of record, and opening it has gathered nothing.
3. **Given** the page, **When** it is drawn, **Then** it is part of the account area, titled "Your data" with its lead under the title, and its trail is the account area, then the page.
4. **Given** somebody not signed in, **When** they open the page or ask for a copy, **Then** they are sent to sign in and nothing is gathered.
5. **Given** the page's address, **When** anyone tries to give it a person, an account or an identifier, **Then** there is no such address: the page acts only on the signed-in person.
6. **Given** the page and the copy, **When** their wording is read, **Then** every string is in the package's English catalog, and none claims compliance or names a regulation.

### US-2 — A signed-in person confirms who they are before reaching their copy — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a signed-in person who has not confirmed who they are recently, **When** they open the page or ask for a copy, **Then** they are sent to django-allauth's confirmation page, and nothing is gathered until they have confirmed.
2. **Given** a person who confirmed a moment ago, **When** they open the page, **Then** it opens without asking again.
3. **Given** an account with nothing to confirm with, no password and no second factor, **When** its person opens the page, **Then** it opens without asking, as allauth treats such an account on its own sensitive pages.

### US-3 — A signed-in person downloads one file holding their records — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a confirmed person, **When** they press the button, **Then** they receive one `.zip` download named `copy-of-your-data-<date>.zip`, holding `index.html`, `data.json` and each file the declared kinds name for them, with its bytes.
2. **Given** that download, **When** `index.html` is opened, **Then** it reads in a web browser with nothing installed and no network, its stylesheet inline: a contents list, then a section for each kind the person has records of, in the declared order, and the package's own section last.
3. **Given** that download, **When** its two parts are compared, **Then** they carry the same records under the same kinds in the same order, each kind named, and the copy says when it was made and for whom.
4. **Given** a declared kind the person has no records of, **When** the copy is made, **Then** neither part holds that kind; **given** a person who has agreed to nothing, **Then** neither part holds the package's own section.
5. **Given** a person with no records of any kind, **When** they download a copy, **Then** the readable part says it holds no records about them.
6. **Given** two people with records of the same kinds, **When** one of them makes a copy, **Then** it holds nothing belonging to the other.
7. **Given** a copy that has been downloaded, **When** the database and the site's file storage are examined, **Then** nothing of the copy has been kept, and the temporary file it was built in has been closed.

### US-4 — A signed-in person finds in their copy what they agreed to, with the wording they were shown — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a person who has accepted documents, **When** their copy is read, **Then** it holds their acceptances, each naming the document, the version and when it was accepted, with the wording stored for that version when it was published.
2. **Given** the readable part, **When** an acceptance is shown, **Then** its wording is folded away under "The wording you agreed to", to be opened in place.

### US-5 — A signed-in person is told when their copy could not be made — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a declared kind whose records cannot be read, a file that cannot be opened, a kind's own template that fails, or a value that cannot be written, **When** the person asks for a copy, **Then** they receive no download, the page is shown again with an alert saying the copy could not be made and nothing was downloaded, in words that reveal nothing about the project, and the response's status is 500.
2. **Given** such a failure, **When** the attempt ends, **Then** no temporary file is left open.

### US-6 — A developer offers the "Your data" page by declaring what the project holds — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a project that does not set `MVP_COMPLIANCE_PERSONAL_DATA`, **When** it runs, **Then** the page's address does not resolve, the menu has no entry for it, and nothing fails.
2. **Given** a project that declares its kinds and mounts the package's URLs and django-mvp's account area, **When** it runs, **Then** the page is at `data/` under the package's prefix, by the URL name `mvp_compliance:personal-data`, and the menu leads to it.
3. **Given** a project that declares an empty list, **When** a person opens the page, **Then** it is there, and a copy holds at most the package's own section.
4. **Given** a project that mounts no account area, **When** anyone requests the page, signed in or not, **Then** it answers "not found", and nobody is sent to sign in for a page that is not there.
5. **Given** a project without `allauth.account` installed, **When** a confirmed person opens the page, **Then** it answers "not found" and gathers nothing.

### US-7 — A developer finds a failed copy in the log, naming the kind — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a copy that fails, whatever failed, **When** the project's log is read, **Then** it holds one error from `mvp_compliance.views` naming the dotted path of the kind that failed, carrying a `PersonalDataError` whose `kind` is that path and whose cause is the original exception.

### US-8 — A developer hears about every copy made — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** project code connected to `personal_data_copied`, **When** a person downloads a copy, **Then** it is called once, with `user`, the person, and `kinds`, the key of each kind the copy holds in order, with `agreements` last when the person has agreed to something.
2. **Given** a copy that could not be made, **When** the attempt ends, **Then** the signal is not sent.
3. **Given** a connected receiver that raises, **When** a person downloads a copy, **Then** the person still receives it, and the failure is logged at ERROR.

## Behaviour

### The page and its place in the account area

`PersonalDataView` extends django-mvp's `mvp/account/base.html`, fills `account.content`, and is titled "Your data" with the lead "Download a copy of what this site holds about you, as a single file."; its trail is "Account Center", then the page. The page says the copy is a single `.zip` file holding a page any browser opens, the same records in a JSON file, and the uploaded files, and holds one form with a "Download a copy" button. It names no kind and reads nothing until the form is sent. Its menu entry, "Your data" (`personal-data`, icon `download`), sits in `AccountCenterMenu` under the "Privacy" heading after "Documents you agreed to" and before "Delete account"; the heading itself is FS-009's. The entry is offered under the same condition the page is mounted, `personal_data_declared()`, so the menu never tries to reach a page that is not there.

### Whether the page exists

`mvp_compliance/urls.py` adds `data/` only while `personal_data_declared()` is true, an empty list included; nothing declared is imported there, so a path that cannot be imported is left to the system check (FS-011). Declaring is the project saying what the copy covers. The slug `data` is reserved, so no document takes the address (FS-001). `PersonalDataView.dispatch()` answers "not found" before the sign-in check when `account-center` does not reverse or `allauth.account` is not installed, so on such a project the address is "not found" for everyone. No other setting is involved.

### Who may have a copy

The page needs a signed-in person (`LoginRequiredMixin`) and sends anyone else to sign in. Its `get` and `post` are both guarded by django-allauth's `reauthentication_required`, so opening the page is what asks a person who has not confirmed recently (allauth's `ACCOUNT_REAUTHENTICATION_TIMEOUT`, 300 seconds by default) to confirm on allauth's own page, which sends them back; a download asked for after the confirmation has expired is replayed by allauth once they confirm. The package follows allauth's judgement of who must confirm and adds no rule of its own, so an account with no password and no second factor is let through. The route takes no argument and the view reads only `request.user`, asking each kind for that person only.

### What the copy holds

`PersonalDataView.get_kinds()` returns the declared kinds followed by `AgreementsPersonalData`, the package's own section, which is never declared and whose key is `agreements`. `PersonalDataCopy.collect()` reads every kind before anything is written and leaves out a kind with no rows, the package's section included. `PersonalDataCopy.write()` writes the zip: `index.html`, drawn from `mvp_compliance/copy/index.html` with django-mvp's stylesheet inline and the site's default theme, naming the site (django-mvp's sidebar title, or the request's host) and the time made, with a contents list and one section per kind; `data.json`, holding `made_at`, `person` (the sign-in name) and the sections, each with its `key`, `heading`, `fields` (name to label) and `records` keyed by field name, a file being its path in the zip; and `files/`, each file copied in from its storage. How each kind's values are laid out and labelled is FS-011. The package's own section reads the person's acceptances from `records.produce()` for `Acceptance.subject_of(user)`, so the acceptances and their stored wording are what the staff page shows (FS-010), and lists each with its document, version, the time agreed, the address agreed from when any acceptance holds one (a column, "Address you agreed from", with the section's description saying so, so the one page addressed to the person does not leave out what the staff page shows) and the wording folded in a `<details>` element. The section is selected from the answer by its key, `acceptances`, not by position.

### Built while the person waits, and kept nowhere

The copy is built in a temporary file (`tempfile.SpooledTemporaryFile`, held in memory up to `PersonalDataView.spool_bytes`, ten megabytes, then on disk) and returned as a `FileResponse` attachment, which closes the file once it has been sent. Nothing is written to the database or to the site's storage, there is no record that a copy was made, and each request builds a copy afresh from what is held at that moment. There is no limit on how often a person asks; a site that needs one applies its own. The person chooses nothing: no period and no format. The copy carries the time it was made, so two copies can be told apart; the package's own section carries only the times stored on the acceptances.

### A copy that cannot be made

Reading a kind, opening a file, drawing a kind's own template and encoding a section's data each run under `PersonalDataCopy.guard()`, which turns any failure into a `PersonalDataError` naming the kind's dotted path, raised from the original. `PersonalDataView.post()` catches it, closes the temporary file, logs the error with the kind, and draws the page again with an error alert, "Your copy could not be made, and nothing was downloaded. The site has been told. If this keeps happening, contact the site.", and the status 500. No part of a copy is ever handed over.

### Who may have a copy, and the agreement check

A person who is stopped by the site-wide agreement check (FS-008) is not stopped on the way. allauth's confirmation pages, `account_reauthenticate` and `mfa_reauthenticate`, stay reachable like every address the package serves (FS-008), so a person who will not agree to new terms can still confirm who they are, take their data, without agreeing first.

### Telling the project

`mvp_compliance.signals.personal_data_copied` is sent with `send_robust` by `PersonalDataView`, once the copy has been written and the download is about to start, with `user` and `kinds`. A receiver that raises is logged and never costs the person their copy. Whatever a receiver keeps is the project's own record.

### Wording

Every string the page and the copy show is translatable and in the package's English catalog. Neither the page, the copy nor the documentation claims the copy is everything the site holds or names any regulation.

## Decisions

Full reasoning, rejected alternatives and history: [decisions.md](decisions.md). Research: [research.md](research.md). The maintainer's planning notes: [planning-notes.md](planning-notes.md).

- **The page exists only while the project declares what it holds**, an empty list included (ADR 0027).
- **A copy is whole or not given**, and names every kind it holds without claiming to be everything; that is how the person's copy accepts a project's own code where the staff page does not (ADR 0027, ADR 0012).
- **A copy carries the time it was made**, unlike the staff answer (ADR 0027, ADR 0013).
- **Confirming who the person is is django-allauth's**, guarding the whole page, and an account with nothing to confirm with is let through (ADR 0028).
- **Nothing to choose**: no period and no format.
- **Nothing recorded, no limit**; the project hears through a signal and decides what to keep.
- **Built while the person waits**; preparing it in the background is issue https://github.com/django-mvp/django-mvp-compliance/issues/116.
- **The machine-readable part holds stored values, the readable part their labels.**

## Out of scope

- Declaring the kinds, writing a `PersonalData` class, what each value becomes, the django-allauth requirement and the declaration's checks: FS-011.
- The "Privacy" heading in the account area's menu, and the "Documents you agreed to" page beside this one: FS-009.
- Deleting an account, and the "Delete account" page that links to this one: FS-013.
- The reserved slug `data`: FS-001.
- The acceptance record the package's own section reads: FS-007; the staff page that produces what the package holds about a person, which keeps to consent only: FS-010.
- Preparing a copy in the background and telling the person when it is ready: issue https://github.com/django-mvp/django-mvp-compliance/issues/116, a roadmap item with no spec yet.
- Replacing the page's or the copy's templates: FS-014.

## Code

- `mvp_compliance/views.py` (`PersonalDataView`: `page_title`, `page_lead`, `spool_bytes`, `dispatch`, `get_breadcrumbs`, `get_kinds`, `post`; `reauthentication_required` from `allauth.account.decorators`)
- `mvp_compliance/personal_data.py` (`PersonalDataCopy`: `collect`, `guard`, `write`, `get_json`, `get_data`, `get_page`, `get_section`, `get_stored`, `get_value`; `AgreementsPersonalData`; `personal_data_declared`)
- `mvp_compliance/exceptions.py` (`PersonalDataError`)
- `mvp_compliance/signals.py` (`personal_data_copied`)
- `mvp_compliance/urls.py` (route `data/`, URL name `personal-data`, mounted while `personal_data_declared()`)
- `mvp_compliance/menus.py` (`MenuItem` `personal-data` under the `privacy` `MenuGroup`, with its `check`)
- `mvp_compliance/records.py` (`produce`, read for the package's own section)
- `mvp_compliance/templates/mvp_compliance/personal_data.html` (block `account.content`; `c-alert` with `data-copy-failed`), `mvp_compliance/templates/mvp_compliance/copy/index.html`, `mvp_compliance/templates/cotton/compliance/copy_value.html`
- `mvp_compliance/locale/en/LC_MESSAGES/django.po`
- Docs: `docs/how-to/declare-what-the-project-holds-about-a-person.md` (What a person gets, Hearing about each copy), `docs/pages.md` (The menu), `README.md`, `CONTEXT.md` (**Copy**), `docs/adr/0027-a-persons-copy-of-their-data-is-built-from-kinds-the-project-declares.md`, `docs/adr/0028-a-person-confirms-who-they-are-with-django-allauth-before-a-copy.md`
