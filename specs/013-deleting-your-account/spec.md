# FS-013: Deleting one's own account

**Serves**: G9 (A person can ask for a copy of their data, or for it to be deleted, from the account area, and the project decides what happens next), G5 (The pages look and behave like the rest of the site without the project writing templates), G2 (What a person agreed to can be produced later, exactly as they saw it)

A signed-in person opens "Delete account" in the account area django-mvp provides. The page lists what will be deleted, their account first and then each kind of record the project declares about a person (FS-011), and what is kept: by default, the record of each version they agreed to, which outlives the account as evidence. It says the deletion cannot be undone and points to their copy of their data first. They confirm who they are on django-allauth's own page, then type their email address to say they mean it. The project's own declaration deletes each kind, the package removes the account, all in one transaction, and the person is signed out wherever they were signed in and told it is done. A deletion is complete or it does not happen: if any step fails, the account and everything in the database are as they were, the person stays signed in and is told, and the log names the kind. A developer offers this by saying, for each declared kind, how its records are deleted: deleted with the person, gone with the account already, or by the project's own code. Deletion is offered only while every kind says how, so the page never promises more than the deletion does, and a project that declared its kinds for the copy alone is unchanged. The package keeps no record of a deletion; it sends a signal once each has committed. There is no waiting period, no undo and no approval by staff, and every route acts on the signed-in person only.

## User stories

### US-1 — A signed-in person opens "Delete account" and sees what will be deleted and what is kept — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a site that says how every declared kind is deleted and a signed-in person, **When** they look at the account area's menu, **Then** its "Privacy" heading holds a "Delete account" entry, and following it opens the page.
2. **Given** the page, **When** a confirmed person opens it, **Then** it lists under "What will be deleted" their account first, then every declared kind by its heading and description, in the order the project declared them, and opening it has deleted nothing.
3. **Given** a site where acceptances outlive the removal of an account, the default, **When** the page is shown, **Then** the documents the person agreed to are listed apart under "What is kept"; **given** a site where they do not, **Then** they are listed under "What will be deleted", last.
4. **Given** a site that offers a copy of a person's data, **When** the page is shown, **Then** it says deleting cannot be undone and links to that copy before the person is asked to confirm anything.
5. **Given** somebody not signed in, **When** they open the page or ask for a deletion, **Then** they are sent to sign in and nothing is deleted.
6. **Given** the page's address, **When** anyone tries to give it a person, an account or an identifier, **Then** there is no such address: the page acts only on the signed-in person.
7. **Given** the page, **When** it is drawn, **Then** it is part of the account area, titled "Delete your account" with its lead under the title, and its trail is the account area, then the page.
8. **Given** the page, its confirmation and the page shown after a deletion, **When** their wording is read, **Then** every string is in the package's English catalog, and none claims compliance or names a regulation.

### US-2 — A signed-in person confirms who they are, then types their email address to say they mean it — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a signed-in person who has not confirmed who they are recently, **When** they open the page or ask for the deletion, **Then** they are sent to django-allauth's confirmation page, and nothing is deleted until they have confirmed.
2. **Given** an account with nothing to confirm with, no password and no second factor, **When** its person opens the page or asks for the deletion, **Then** they are not asked to confirm, as for a copy of their data.
3. **Given** a confirmed person, **When** the page is drawn, **Then** it asks them to type their email address, showing it, and the delete button stays disabled until what they type matches.
4. **Given** an entry that is empty, absent or different, **When** it reaches the server, **Then** nothing is deleted, an alert above the title says the account was not deleted because what they typed did not match, and the field shows why.
5. **Given** an account with no email address, **When** the page asks for confirmation, **Then** it asks for the username instead, and an email address is refused.
6. **Given** the address typed in another case or with spaces around it, **When** it is sent, **Then** it is accepted.
7. **Given** a deletion asked for before confirming who they are, **When** the person confirms on allauth's page, **Then** the request is replayed and the account is deleted, with no second typing.
8. **Given** a request without the form's CSRF token, **When** it reaches the page, **Then** it is refused and nothing is deleted.

### US-3 — A signed-in person deletes their account and is signed out everywhere — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a person who has confirmed both, **When** the deletion runs, **Then** each declared kind's deletion runs once, for that person, in the declared order, and then the account itself is removed.
2. **Given** a deletion that has completed, **When** the person's browser makes its next request, **Then** they are signed out, and they are on a page saying their account and the records listed have been deleted and they have been signed out.
3. **Given** another browser signed in as the account, **When** it makes its next request after the deletion, **Then** it is no longer signed in.
4. **Given** the page shown after a deletion, **When** anyone opens it, **Then** it answers with nobody signed in.
5. **Given** an account that has been deleted, **When** anyone signs in with its details, **Then** the sign-in fails.
6. **Given** a person who has accepted documents, **When** their account is deleted on a site using the package's default setting, **Then** every one of their acceptances is still recorded, still naming the version accepted and when, and no longer linked to an account; **given** a site that has set acceptances to go with a removed account, **Then** they go with it.
7. **Given** two people with records of the same kinds, **When** one of them deletes their account, **Then** nothing belonging to the other is changed.
8. **Given** a second tab sending the deletion again once the account is gone, **When** it arrives, **Then** it finds nobody signed in, is sent to sign in, and nothing else happens.

### US-4 — A signed-in person is told when their account could not be deleted — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a declared kind whose deletion fails, **When** the person confirms the deletion, **Then** the account is still there, nothing held in the database about them has changed, they are still signed in, and the page is shown again with an alert saying the account could not be deleted and nothing was removed, in words that reveal nothing about the project, with the status 500.
2. **Given** a row of the project's own that refuses the removal of the account, such as a protected foreign key, **When** the deletion runs, **Then** the same holds: nothing is deleted.

### US-5 — A developer says how each declared kind's records are deleted — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a declared kind with `erasure = PersonalData.DELETE`, **When** a person's account is deleted, **Then** the rows its `get_queryset(user)` returns for that person are gone, and nobody else's.
2. **Given** a kind with `erasure = PersonalData.WITH_ACCOUNT`, **When** a person's account is deleted, **Then** the package does nothing for that kind before removing the account, and rows that go with the account by its own foreign keys go with it.
3. **Given** a kind that overrides `erase(user)`, **When** a person's account is deleted, **Then** that code runs once, for that person, before the account is removed.
4. **Given** a kind that sets neither, **When** its `erase` is called, **Then** it raises `NotImplementedError` naming its class.
5. **Given** a kind, **When** `says_how_erased` is read, **Then** it is true when the kind sets `erasure` or overrides `erase`; a subclass of a kind that overrides `erase` inherits the override, and a subclass of a silent kind is still silent.

### US-6 — A developer offers deletion only when every declared kind says how — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a project whose declared kinds each say how they are deleted, **When** it runs, **Then** the page is at `delete/` under the package's prefix, by the URL name `mvp_compliance:delete-account`, and the menu leads to it.
2. **Given** a project where some or all declared kinds say nothing about deletion, **When** it runs, **Then** there is no deletion page and no menu entry, nothing fails, and the copy of a person's data works as before.
3. **Given** a project that does not set `MVP_COMPLIANCE_PERSONAL_DATA`, or sets it to an empty list, **When** it runs, **Then** there is no deletion page and no menu entry.
4. **Given** a declared kind that cannot be imported, **When** `deletion_offered()` is asked, **Then** it answers false without raising, the project's URLs still load, and the system check reports the path (FS-011).
5. **Given** a project that mounts no account area, or does not install `allauth.account`, **When** anyone requests the page, **Then** it answers "not found", and nothing is deleted.

### US-7 — A developer is told at start-up about a kind that does not say how its records are deleted — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** declared kinds of which some say how they are deleted and some do not, **When** `manage.py check` runs, **Then** each kind that says nothing is its own `mvp_compliance.E009` error, naming its path.
2. **Given** a kind whose `erasure` is neither `PersonalData.DELETE` nor `PersonalData.WITH_ACCOUNT`, **When** the checks run, **Then** `mvp_compliance.E009` names it.
3. **Given** declared kinds of which none says anything about deletion, or all say how, **When** the checks run, **Then** nothing about deletion is reported.

### US-8 — A developer removes a kind's files only once the deletion has committed — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a kind whose `erase` hands the removal of its files to `transaction.on_commit`, **When** the removal fails after the deletion has committed, **Then** the account stays deleted, the person is told it is done, and the failure is logged.

### US-9 — A developer finds a failed deletion in the log, naming the kind — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a deletion that fails, **When** the project's log is read, **Then** it holds one error from `mvp_compliance.views` naming the dotted path of the kind that failed, or `account` when the account itself could not be removed, with the original exception as the cause of an `AccountDeletionError`.

### US-10 — A developer runs the same deletion from their own code — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a user and the declared kinds, **When** `delete_account(user, kinds)` is called, **Then** each kind's `erase` runs once in order, then the account is removed, in one transaction.
2. **Given** a kind or the account's removal that fails, **When** `delete_account` is called, **Then** it raises `AccountDeletionError` naming the kind, or `account`, and nothing is deleted.

### US-11 — A developer hears about every account deleted — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** project code connected to `account_deleted`, **When** a person's account is deleted, **Then** it is called once, after the deletion has committed, with `user`, the deleted account with its primary key now `None` and its other fields as they were, `subject`, its primary key as text, the value its surviving acceptances carry, and `kinds`, the key of each declared kind deleted, in order.
2. **Given** a deletion that could not be done, **When** the attempt ends, **Then** the signal is not sent.
3. **Given** a connected receiver that raises, **When** a person's account is deleted, **Then** the account stays deleted, the person is still sent to the page saying it is done, and the failure is logged.

## Behaviour

### How a kind says how it is deleted

A declared kind (FS-011) says how its records are deleted in one of three ways. `erasure = PersonalData.DELETE` deletes what its `get_queryset(user)` returns for the person, with no code beyond the declaration it already has. `erasure = PersonalData.WITH_ACCOUNT` says the account's own deletion removes its rows, a profile or any model whose foreign key to the user cascades, so nothing more is done. Overriding `erase(user)` runs the project's own code, for anything that is not deleting rows: removing files, cancelling something held by another service, or stripping a record that must be kept of the person's details. A kind that does neither raises `NotImplementedError` from `erase`. `PersonalData.says_how_erased` reports whether a kind says how; a kind "says how" when `erasure` is set or `erase` is overridden.

### When deletion is offered

`deletion_offered()` is true only when `MVP_COMPLIANCE_PERSONAL_DATA` lists at least one kind and every kind is a `PersonalData` that says how it is erased. It never raises: an absent or empty setting, a silent kind and a kind that cannot be imported all make it false, and the system check reports the import. `mvp_compliance/urls.py` adds `delete/` (the name `delete-account`) only while it is true, and the "Delete account" entry (`delete-account`, icon `delete`) under the account area's "Privacy" heading, last, carries it as its check, so the menu never tries to reach a page that is not there. The declarations are the only switch: there is no setting of its own, and a project whose kinds say nothing about deletion has no page and no error. Once one kind says how, every other must: `check_erasure` reports each silent kind, and each `erasure` that is neither constant, as `mvp_compliance.E009`. `DeleteAccountView.dispatch()` answers "not found" before the sign-in check when `account-center` does not reverse or `allauth.account` is not installed. The page shown after a deletion, `deleted/` (the name `account-deleted`), needs nobody signed in, holds nothing about anybody, and is always routed. The slugs `delete` and `deleted` are reserved (FS-001).

### The page

`DeleteAccountView` extends `mvp/account/base.html`, fills `account.content`, and is titled "Delete your account" with the lead "Remove your account and what this site holds about you."; its trail is "Account Center", then the page. Under "What will be deleted" it lists the account, "Your sign-in details. You will be signed out and cannot sign in again.", then each declared kind by `heading` and `description`, gathering nothing. While `acceptances_survive_account_removal()` is true, the documents the person agreed to are listed under "What is kept" as the record of each version agreed to and when; otherwise the package's own section is listed last under what will be deleted. A card says "Deleting cannot be undone." and, while `mvp_compliance:personal-data` reverses, links to the copy (FS-012); without it the page states only that deleting cannot be undone.

### The agreement check does not stand in the way

A person who is stopped by the site-wide agreement check (FS-008) is not stopped on the way. allauth's confirmation pages, `account_reauthenticate` and `mfa_reauthenticate`, stay reachable like every address the package serves (FS-008), so a person who will not agree to new terms can still confirm who they are, delete their account, without agreeing first.

### Confirming

The page's `get` and `post` are guarded by django-allauth's `reauthentication_required`, exactly as the copy page is, so a person who has not confirmed recently confirms on allauth's own page first, and allauth's rule is followed for an account with nothing to confirm with. A deletion sent before confirming is replayed by allauth once the person has. `csrf_protect` on the view keeps the replayed request checked. The person then types their email address, or their username when the account has none, into `DeleteAccountForm`, compared ignoring case and surrounding spaces; the field carries what it expects in `data-expected`, and `mvp_compliance/delete_account.js` keeps the "Delete my account" button disabled until it matches. A refused entry, empty or different, draws the page again with an alert above the title and the field's error, `required` or `mismatch`, and deletes nothing. The email address is asked for rather than a fixed word because it needs no translation and names the account being deleted.

### The deletion

A correct entry calls `delete_account(user, kinds)` in `mvp_compliance/deletion.py`: inside one `transaction.atomic()`, each kind's `erase(user)` in the declared order, then `user.delete()`, Django's own deletion of the user, so every `on_delete` the project's models declare runs as for any account removal. Acceptances follow the existing setting through their own foreign key (FS-007): kept and unlinked by default, removed when the setting says so; the deletion offers no other way to remove them. A version the person published goes on naming its publisher as "Account removed" (FS-001). If any kind, the removal of the account or the commit raises, the whole transaction rolls back and `AccountDeletionError` is raised, naming the kind's dotted path or `account`, from the original error; a step a kind registered with `transaction.on_commit` that fails once the deletion has committed is logged, and the deletion stands. The view then calls `logout(request)`, which flushes the browser's session; every other browser signed in as the account is signed out on its next request because the account no longer exists. The person is sent to `mvp_compliance:account-deleted`, served by `AccountDeletedView`, which says their account and the records listed have been deleted and that they have been signed out, with a button to the home page. The package treats every account alike, the site's only superuser included; a project that must keep one makes its own kind refuse, and the deletion does not happen. The deletion is immediate: no waiting period, no undo, no approval by staff.

### Files

Django never deletes a stored file when its row goes, and rolling the database back cannot restore a file already removed. So a kind that removes files collects their names, deletes its rows, and hands the removal of the files to `transaction.on_commit` from its own `erase`; the files go only once the deletion has committed. The package itself never deletes a file. The demo's `Uploads` kind does exactly this. "Nothing in the database changes" after a failure holds for the database; files or services outside it that a kind's own code has already changed are that code's responsibility, and a kind whose deletion cannot be undone is best declared last.

### A deletion that fails

`DeleteAccountView.post()` catches `AccountDeletionError`, logs it at ERROR naming the kind, and draws the page again with the alert "Your account could not be deleted, and nothing was removed. The site has been told. If this keeps happening, contact the site." and the status 500. The person stays signed in.

### Telling the project

Once the deletion has succeeded and the browser is signed out, `DeleteAccountView.post()` registers `announce()` with `transaction.on_commit`, so a project's receiver never hears of a deletion that an outer transaction rolls back. `announce()` sends `mvp_compliance.signals.account_deleted` with `send_robust`, with `user`, `subject` and `kinds`; a receiver that raises is logged and changes nothing. A site that wants a period of grace, a last email, or a record of the deletion builds it on the signal; whatever it keeps is the project's own record. The package keeps no record of a deletion.

### The constitution

Article XIII says the package never deletes data held in another application's models. Two deletions are named as the exception (ADR 0029): the signed-in person's own account, at their request, once every declared kind has run its deletion; and the rows a declared kind's own `get_queryset(user)` returns, when that kind sets `erasure = PersonalData.DELETE`, reached through the same hook the copy reads. Nothing else the project holds is touched except by the project's own `erase`.

### Wording

Every string the page, its confirmation and the page after it show is translatable and in the package's English catalog. Neither the page, anything shown after it, nor the documentation claims the deletion removes everything the site holds, or names any regulation.

## Decisions

Full reasoning, rejected alternatives and history: [decisions.md](decisions.md). Research: [research.md](research.md). The maintainer's planning notes: [planning-notes.md](planning-notes.md).

- **The package removes the account**, after every kind has run its deletion, so a page that says the account is deleted never depends on each project remembering the last step; Article XIII names it (ADR 0029).
- **The kinds declared for the copy are the kinds that say how they are deleted**, so what the page lists and what the deletion runs come from one place.
- **Two ready-made values and an override**: `DELETE`, `WITH_ACCOUNT`, or `erase(user)` (ADR 0029).
- **Deletion is switched on by the declarations alone**, only when every kind says how; a kind that says nothing once another does is an error at start-up.
- **One transaction, whole or nothing**; files go in `on_commit` from the kind's own code, and the package never deletes a file (ADR 0029).
- **Immediate**: no waiting period, no undo, no approval by staff.
- **Acceptances follow the existing setting** (ADR 0008), and this offers no other way to remove them (ADR 0015).
- **The person types their email address** to confirm, after confirming who they are with django-allauth.
- **The deletion is a function, `delete_account`, the view calls.**

## Out of scope

- Declaring the kinds, writing a `PersonalData` class, the django-allauth requirement and the declaration's other checks: FS-011.
- Downloading a copy of one's data, which this page links to: FS-012.
- The "Privacy" heading in the account area's menu: FS-009.
- The acceptance record, and the setting that decides whether acceptances outlive an account: FS-007.
- A version's publisher shown as "Account removed", and the reserved slugs `delete` and `deleted`: FS-001.
- A waiting period, a way to undo a deletion, or a member of staff approving it: not part of the package; a site builds them on the signal.
- Deleting another person's account: not part of the package.
- Preparing a copy in the background: issue https://github.com/django-mvp/django-mvp-compliance/issues/116, a roadmap item with no spec yet.
- Replacing the page's templates: FS-014.

## Code

- `mvp_compliance/personal_data.py` (`PersonalData.erasure`, `PersonalData.DELETE`, `PersonalData.WITH_ACCOUNT`, `PersonalData.erase`, `PersonalData.says_how_erased`, `deletion_offered`, `kind_path`, `get_personal_data`)
- `mvp_compliance/deletion.py` (`delete_account`)
- `mvp_compliance/forms.py` (`DeleteAccountForm`: `clean_confirmation`)
- `mvp_compliance/views.py` (`AccountAreaMixin`: `dispatch`, `get_breadcrumbs`; `DeleteAccountView`: `page_title`, `page_lead`, `get_context_data`, `get_form`, `post`, `announce`; `AccountDeletedView`: `get_context_data`)
- `mvp_compliance/exceptions.py` (`AccountDeletionError`)
- `mvp_compliance/signals.py` (`account_deleted`)
- `mvp_compliance/checks.py` (`check_erasure`; id `mvp_compliance.E009`)
- `mvp_compliance/urls.py` (route `delete/`, URL name `delete-account`, mounted while `deletion_offered()`; route `deleted/`, URL name `account-deleted`)
- `mvp_compliance/menus.py` (`MenuItem` `delete-account` under the `privacy` `MenuGroup`, with its `check`)
- `mvp_compliance/models.py` (`acceptances_survive_account_removal`)
- `mvp_compliance/templates/mvp_compliance/delete_account.html` (block `account.content`; `c-alert` with `data-deletion-failed` and `data-not-deleted`; `c-mvp.form`), `mvp_compliance/templates/mvp_compliance/account_deleted.html`
- `mvp_compliance/static/mvp_compliance/delete_account.js`
- `mvp_compliance/locale/en/LC_MESSAGES/django.po`
- `demo/personal_data.py` (`Uploads.erase`, `Profile`)
- Docs: `docs/how-to/delete-an-account.md`, `docs/pages.md` (The menu), `README.md`, `CONTEXT.md` (**Account deletion**, **Declared kind**), `CONSTITUTION.md` (Article XIII), `docs/adr/0029-the-package-removes-the-persons-own-account.md`, `docs/adr/0008-an-acceptance-outlives-the-account-it-names.md`, `docs/adr/0015-acceptances-are-never-erased-on-request.md`
