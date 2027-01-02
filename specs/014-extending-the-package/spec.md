# FS-014: Extending the package

**Serves**: G5 (The pages look and behave like the rest of the site without the project writing templates)

Every page the package serves is drawn inside the project's django-mvp shell with no template written by the project, and a project whose design needs a page to look different replaces that page's template in the usual Django way: it places a template at the same path, in a directory listed in `TEMPLATES["DIRS"]` or in an app listed before `mvp_compliance`, and Django finds it first. No setting changes and the package is not forked. The view still does the work, so a replaced page still finds what to show, records what it records and sends a person where it sends them; the template only draws what it is given and sends back what the view reads. Each page's template, the blocks it fills and what it is given are listed here, with what the form on the page that asks and on the page for deleting an account must send back. The row the page that asks draws for each outstanding document is a Cotton component, `c-compliance.outstanding`, which a project's own template can use, and the package's script for that page works on any page that keeps the three hooks it looks for. A developer links to any page by its URL name. The emails are replaced the same way, as FS-006 describes, and adjusting the page that asks by subclassing its view is FS-008.

## User stories

### US-1 — A developer restyles a document's page with a template of their own — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a template at `mvp_compliance/document_detail.html` in a directory the project lists in `TEMPLATES["DIRS"]`, **When** a document's page is served, **Then** the project's template is used, the package's is not, and no setting was changed.
2. **Given** that template, **When** it is rendered, **Then** it is given `document`; `version`, the version shown, carrying `replaced_at`, the date the next version was published, or `None` for the version in force; `versions`, every published version of the document, newest first; `documents`, every document with a version in force, in name order; and django-mvp's `page` context with the title and breadcrumbs.
3. **Given** a project template that extends `page_view.html` and fills only `page.content`, writing out `version.html` with `|safe`, **When** the page is served, **Then** it is drawn inside the shell and shows the HTML stored at publication as it is, with nothing rendered from Markdown.

### US-2 — A developer restyles the comparison with a template of their own — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a template at `mvp_compliance/comparison.html` in the project's templates, **When** a comparison is opened, **Then** the project's template is used, and the comparison is worked out as before.
2. **Given** that template, **When** it is rendered, **Then** it is given `comparison`, a `Comparison` of the two versions named by `from` and `to`, with `older`, `newer`, `same` and `html()`; `versions`, every published version of the document, newest first; `document`; `documents`, every document with a version in force, in name order; and django-mvp's `page` context.

### US-3 — A developer replaces the page that asks, and it still records and sends the person on — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a template at `mvp_compliance/agreement.html` in the project's templates, **When** a signed-in person with something outstanding opens the page, **Then** the project's template is used.
2. **Given** that template, **When** it is rendered, **Then** it is given `entries`, one per outstanding document, required first, each with `document`, `version`, `optional`, `field`, `changes` and `since`; `required_count`; `destination`; `redirect_field_name`; and, after a submission, `failed`, `missing` or `changed`.
3. **Given** a project template whose form sends `agree` with `entry.field.value` for each toggle that is on, `listed` with `entry.version.pk` for each entry shown, a field named `redirect_field_name` carrying `destination`, and the CSRF token, **When** a person agrees to everything required and submits, **Then** each acceptance is recorded and the person is sent on to the address they were heading for, as from the package's page.
4. **Given** a project template whose form sends no `listed` field, **When** a person submits leaving something required, **Then** what was agreed to is recorded and the page is drawn again as `changed`, not `missing`, and the person is not sent on.
5. **Given** a submission whose acceptances could not be stored, **When** the project's template is drawn again, **Then** it is given `failed`, and each entry whose toggle was on carries `checked` in its `field`.

### US-4 — A developer draws each outstanding document with the package's row component — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a project template that draws `<c-compliance.outstanding :document="entry.document" :version="entry.version" :field="entry.field" :optional="entry.optional" :changes="entry.changes" :since="entry.since" />` for each entry, inside a `<ul class="list">` in its form, **When** a person submits the page, **Then** it records and sends the person on as the package's page does, because each row carries its own hidden `listed` field and the toggle's attributes.
2. **Given** a row, **When** it is drawn, **Then** it shows the document's name under the id `document-<slug>`, a "Required" or "Optional" badge, the version's number, a link that opens that exact version's page in a new tab, and a toggle labelled "I agree" carrying every attribute in `field`, `aria-describedby` and `data-required` included.
3. **Given** a row with `since` set, **When** it is drawn, **Then** it carries a "See what's changed" link to the comparison of `since` with the version asked about, opening in a new tab; without `since` it carries none.
4. **Given** a row with `changes`, **When** it is drawn, **Then** it lists each summary under its version's number, newest first, under "What changed since you last agreed"; with none it lists nothing.

### US-5 — A developer keeps the package's script on a page of their own — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a page that loads `{% static 'mvp_compliance/agreement.js' %}` and has a form with the id `agreement`, toggles marked `data-required` and a button of `type="submit"`, **When** a required toggle is off, **Then** the button is disabled, and it is enabled once every required toggle is on.
2. **Given** the package's own page, **When** it is drawn, **Then** the form carries the id `agreement`, each required toggle carries `data-required` and `aria-describedby` naming an id on the page, and the script is loaded.
3. **Given** a page that leaves the script out, or a submission made with the button enabled by other means, **When** something required is left off, **Then** the server draws the page again with `missing` and sends nobody on.

### US-6 — A developer restyles the account area's list of what a person agreed to — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a template at `mvp_compliance/agreed_documents.html` in the project's templates, **When** a signed-in person opens the list, **Then** the project's template is used.
2. **Given** that template, **When** it is rendered, **Then** it is given `entries`, one per document in name order, each with `document`; `shown`, the person's acceptances drawn in the table; `earlier`, the acceptances folded under the count; `newer`, the version in force when the person has not accepted it, otherwise `None`; and `since`, the newest version they accepted, whenever `newer` is set. Each acceptance carries its `version` and `accepted_at`.
3. **Given** a template at `mvp_compliance/_agreed_version_rows.html` in the project's templates and none for the list, **When** the list is drawn, **Then** the package's list draws its rows with the project's partial, given `acceptances` and `document`.

### US-7 — A developer restyles the "Your data", "Delete account" and "deleted" pages — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** templates at `mvp_compliance/personal_data.html`, `mvp_compliance/delete_account.html` and `mvp_compliance/account_deleted.html` in the project's templates, **When** each page is opened, **Then** the project's template is used.
2. **Given** the "Your data" template, **When** it is rendered, **Then** it is given django-mvp's `page` context, and `failed` after a copy that could not be made; a form that posts to the page's own address with the CSRF token gets the person their copy.
3. **Given** the "Delete account" template, **When** it is rendered, **Then** it is given `sections`, the declared kinds that will be deleted, each with its `key`, `heading` and `description`; `kept`, the agreements when acceptances outlive the account, otherwise absent; `form`, whose one field is `confirmation`; `account_center_url`; `copy_url`, or `None` when the copy page is not mounted; and `failed` after a deletion that could not be carried out.
4. **Given** a "Delete account" template whose form posts `confirmation` with the person's email address, or their username when the account has none, and the CSRF token, **When** it is submitted, **Then** the account is deleted as from the package's page; anything else typed deletes nothing and the template is drawn again with the form's errors.
5. **Given** a page that loads `{% static 'mvp_compliance/delete_account.js' %}`, with a form whose id is `delete-account-form`, an input carrying `data-expected` and a button of `type="submit"`, **When** what is typed differs from `data-expected`, ignoring case and surrounding spaces, **Then** the button is disabled.

### US-8 — A developer links to any of the package's pages by its URL name — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a project that includes `mvp_compliance.urls`, **When** a template links with `{% url 'mvp_compliance:agree' %}`, `{% url 'mvp_compliance:agreed' %}` or `{% url 'mvp_compliance:account-deleted' %}`, **Then** each link opens that page under the project's prefix.
2. **Given** a document's slug, **When** a template links with `{% url 'mvp_compliance:document' '<slug>' %}` or `{% url 'mvp_compliance:comparison' '<slug>' %}` followed by `?from=<number>&to=<number>`, **Then** the link opens that document's page or that comparison.
3. **Given** a project that declares what it holds about a person, **When** a template links with `{% url 'mvp_compliance:personal-data' %}`, **Then** the link opens "Your data"; without a declaration the name does not exist and reversing it raises `NoReverseMatch`.
4. **Given** a project whose declared kinds each say how they are deleted, **When** a template links with `{% url 'mvp_compliance:delete-account' %}`, **Then** the link opens "Delete account"; while any kind says nothing, the name does not exist.

## Behaviour

### How a template is replaced

Every page is a Django view with a `template_name` under `mvp_compliance/`, found through the project's template loaders. A template at the same path in a directory in `TEMPLATES["DIRS"]`, or in an app listed ahead of `mvp_compliance` in `INSTALLED_APPS`, is found first, and the package's is never used for that page. A project template may extend the package's and override only the blocks it wants, or extend django-mvp's base and draw the page from nothing. The view gathers what the page shows and handles every submission, so replacing a template changes how a page looks and nothing about what it does. Strings a project adds are its own to translate; the package's strings, in its page templates and its Cotton components, are in its English catalog. Template names and what each is given are part of what the package offers, and may change between minor versions with a CHANGELOG entry, as for any public name before 1.0 (`CONSTITUTION.md`, Article XV).

### The pages, their templates and what each is given

| Template | Page | Extends, and the blocks it fills | Given |
|---|---|---|---|
| `mvp_compliance/document_detail.html` | `mvp_compliance:document` (FS-004) | `page_view.html`: `page.side`, `page.actions`, `page.content` | `document`, `version` (with `replaced_at`), `versions`, `documents` |
| `mvp_compliance/comparison.html` | `mvp_compliance:comparison` (FS-005) | `page_view.html`: `styles`, `page.side`, `page.actions`, `page.content` | `comparison`, `versions`, `document`, `documents` |
| `mvp_compliance/agreement.html` | `mvp_compliance:agree` (FS-008) | `page_view.html`: `extra_js`, `page.header`, `page.content-wrapper` | `entries`, `required_count`, `destination`, `redirect_field_name`; `failed`, `missing`, `changed` |
| `mvp_compliance/agreed_documents.html` | `mvp_compliance:agreed` (FS-009) | `mvp/account/base.html`: `account.content` | `entries` |
| `mvp_compliance/personal_data.html` | `mvp_compliance:personal-data` (FS-012) | `mvp/account/base.html`: `account.content` | `failed` |
| `mvp_compliance/delete_account.html` | `mvp_compliance:delete-account` (FS-013) | `mvp/account/base.html`: `extra_js`, `account.content` | `sections`, `kept`, `form`, `account_center_url`, `copy_url`, `failed` |
| `mvp_compliance/account_deleted.html` | `mvp_compliance:account-deleted` (FS-013) | `page_view.html`: `page.content-wrapper` | nothing of its own |

Every page is also given django-mvp's `page` context: its title, lead and breadcrumbs, which each view sets (`get_page_title`, `get_page_lead`, `get_breadcrumbs`, or `page_title` and `page_lead`). The list draws its rows through the partial `mvp_compliance/_agreed_version_rows.html`, included with `acceptances` and `document`, which can be replaced on its own.

The document page writes out `version.html` with `|safe`: it is the HTML that passed the sanitiser at publication. The comparison writes out `comparison.html()`, which is already marked safe and adds only its marks to the stored HTML, and, when the two read the same, `comparison.newer.html` with `|safe`. A project template writes them out the same way and renders nothing from Markdown.

### What the page that asks needs back

The page that asks records only what its form sends: `agree` once for each toggle that is on, with the version's id (`entry.field.value`); `listed` once for each entry shown, on or off, with `entry.version.pk`; a field named by `redirect_field_name` (`next`) carrying `destination`; and the CSRF token, which the view requires whether or not the project lists `CsrfViewMiddleware`. `listed` is how the view tells a list that changed while it was open from one that left something required, so a submission without it that leaves something required is always drawn again as `changed`. `entry.field` holds the toggle's attributes: `name` (`agree`), `value`, `id` (`agree-<slug>`), `aria-describedby` (`document-<slug>`), `data-required` on a required entry, and `checked` when the toggle was on in a submission that could not be stored. Hyphenated keys cannot be read in a template, so a template that wants all of them passes the whole `field` to a component's `attrs`, as the package's row does. Which submissions record what, and where the person goes, is FS-008.

### The row component

`cotton/compliance/outstanding.html`, used as `<c-compliance.outstanding>`, draws one outstanding document as an `<li class="list-row">` for a `<ul class="list">`. It takes `document`, `version`, `field`, `optional`, `changes` and `since`, and draws the hidden `listed` field, the document's name under the id `document-<slug>`, a "Required" or "Optional" badge, "Version <number>", a "View document in full" link to the version's `?version=` address and, when `since` is set, a "See what's changed" link to the comparison of `since` with the version, both opening in a new tab and described by the document's name, the summaries in `changes` under "What changed since you last agreed", and a toggle labelled "I agree" given `field` as its attributes. A component rather than an include, because it is the block repeated once per document. The package's own page uses it once per entry.

### The scripts

`mvp_compliance/agreement.js` keeps the submit button disabled until every `data-required` toggle is on. It finds the form by the id `agreement`, the toggles by `data-required` and the button by `type="submit"`, and does nothing on a page with no such form. `mvp_compliance/delete_account.js` keeps the delete button disabled until the input carrying `data-expected` holds that text, ignoring case and surrounding spaces; it finds the form by the id `delete-account-form`. Each is loaded from the page's `extra_js` block with `{% static %}`. Both are a convenience: a project template may keep the hooks and load the script, or leave it out, and the server refuses a submission that leaves something required, or that types the wrong text, whatever the page does.

### The emails

The two ready-made emails are templates too, found the same way: `mvp_compliance/email/version_published_subject.txt` and `version_published_body.txt`, given `version`, `replaced` and `admin_url`; and `mvp_compliance/email/new_version_subject.txt`, `new_version_message.txt` and `new_version_message.html`, given `version`, `replaced`, `document_path` and `comparison_path`. What each says and the scenarios for replacing them are FS-006 (US-3 and US-4).

### Templates that are not pages

The readable page inside a person's copy of their data is drawn from `mvp_compliance/copy/index.html`, with `css`, `theme`, `site_name`, `made_at`, `person` and `sections`, and each value through the Cotton component `c-compliance.copy_value`; a declared kind's own `template_name` is how a project changes how one kind is drawn (FS-011). The admin's screens extend Django's admin templates from `admin/mvp_compliance/document/`, `version/`, `translation/` and `disclosure/`, and hold the buttons that preview, publish, lock, return and produce (FS-002, FS-003, FS-010). Both are found through the template loaders like any other template, and neither is offered for replacement: the admin's screens carry actions a replacement could drop without anyone noticing, and the copy is evidence handed to a person, where a kind's own template already covers the need. The documentation says so in one sentence each.

## Decisions

Research: [research.md](research.md). The maintainer's note on the row component: [planning-notes.md](planning-notes.md).

- **A page is restyled by placing a template at the same path**, with no setting and no fork; Django finds the project's first.
- **The view does the work, the template only draws it**, so a replaced page records and sends people on as before.
- **The row on the page that asks is a Cotton component, not an include**, because it is used once per document.
- **The scripts are conveniences**: the server refuses what they would have stopped, and the hooks a script depends on are asserted from Python because the repository has no JavaScript test runner.
- **Template names and what each is given may change between minor versions**, recorded in the CHANGELOG, as for the rest of the public surface before 1.0.

## Out of scope

- What each page shows and does, drawn by the package's own template: FS-004 (document page), FS-005 (comparison), FS-008 (page that asks), FS-009 (the account area's list), FS-012 ("Your data"), FS-013 ("Delete account" and "deleted").
- Adjusting the page that asks by subclassing its view, `is_optional()` and `record_agreed()`, and mounting a project's own view at its address: FS-008 (US-11).
- Subclassing `DocumentView` to get the line under a document's name in a project's own view: FS-004.
- Changing how many versions the account area's list shows before folding the rest, `AgreedDocumentsView.shown_first`: FS-009.
- What each email says and the scenarios for replacing its templates: FS-006.
- Drawing one declared kind with a template of its own in a person's copy: FS-011.
- Mounting the addresses and the reserved slugs: FS-004 and FS-001.
- The admin's screens: FS-002, FS-003 and FS-010.

## Code

- `mvp_compliance/views.py` (`DocumentView`, `ComparisonView`, `AgreementView`, `AgreedDocumentsView`, `PersonalDataView`, `DeleteAccountView`, `DeleteAccountForm`, `AccountDeletedView`: each `template_name` and `get_context_data`; `AgreementView.redirect_field_name`, `AgreementView.post`)
- `mvp_compliance/urls.py` (`app_name` `mvp_compliance`; URL names `agree`, `agreed`, `account-deleted`, `personal-data`, `delete-account`, `comparison`, `document`)
- `mvp_compliance/personal_data.py` (`personal_data_declared`, `deletion_offered`, `PersonalDataCopy.get_page`, `PersonalDataCopy.get_section`)
- `mvp_compliance/emails.py` (`render_publication_email`, `render_new_version_email`, `SUBJECT_TEMPLATE`, `BODY_TEMPLATE`, `NEW_VERSION_SUBJECT_TEMPLATE`, `NEW_VERSION_TEXT_TEMPLATE`, `NEW_VERSION_HTML_TEMPLATE`)
- `mvp_compliance/templates/mvp_compliance/document_detail.html`, `comparison.html`, `agreement.html`, `agreed_documents.html`, `_agreed_version_rows.html`, `personal_data.html`, `delete_account.html`, `account_deleted.html`, `copy/index.html`, `email/version_published_subject.txt`, `email/version_published_body.txt`, `email/new_version_subject.txt`, `email/new_version_message.txt`, `email/new_version_message.html`
- `mvp_compliance/templates/cotton/compliance/outstanding.html` (`c-compliance.outstanding`), `mvp_compliance/templates/cotton/compliance/copy_value.html` (`c-compliance.copy_value`)
- `mvp_compliance/templates/admin/mvp_compliance/document/change_form.html`, `version/change_form.html`, `version/preview.html`, `version/publish_confirmation.html`, `version/lock_confirmation.html`, `version/return_to_draft_confirmation.html`, `translation/change_form.html`, `translation/preview.html`, `translation/publish_confirmation.html`, `disclosure/produce.html`, `disclosure/acceptances.html`
- `mvp_compliance/static/mvp_compliance/agreement.js`, `mvp_compliance/static/mvp_compliance/delete_account.js`
- `mvp_compliance/locale/en/LC_MESSAGES/django.po`
- Docs: `docs/pages.md` (The address, Overriding a template, Replacing the page that asks), `docs/announcing.md` (Changing the wording, Changing its wording or its look), `CONSTITUTION.md` (Article XV)
