# FS-002: Writing and publishing a document in the admin

**Serves**: G1 (A legal document is reworded and published without touching the repository or waiting for a deploy), G3 (A user who has not accepted the current version is asked to before they continue), G6 (The documents a site actually needs are handled the same way: privacy policy, terms, user agreements, cookie policy)

A compliance editor, whoever is responsible for the wording of a site's legal documents and not assumed to be a developer, an employee or familiar with Markdown, does all of their work in the Django admin, under **Compliance**. They write a version with an editor whose formatting controls stop at headings, bold, italics, lists, links and quotes, and what is stored is ordinary Markdown. A draft can be revised, left alone or discarded, and nobody without the permission to work on documents reaches it at any address. They read a draft back as the public will be served it, rendered by the same rendering publication uses, and they publish it as its own deliberate step, behind its own permission, `publish_version`, through a confirmation that says the wording cannot be changed afterwards. A published version is then readable and offers nothing to edit, and it shows who published it. The next version starts from the wording in force, with a summary of what changed written beside it, and a version saying exactly what the version in force says is refused at publication. On the documents list and each document's own form they see and set a document's name, its slug (suggested from the name, then fixed), its kind and whether it is enforced. Every rule this surface calls on, from immutability to numbering, belongs to the model (FS-001) and is never re-implemented or softened here.

## User stories

### US-1 — A compliance editor writes a version with formatting controls instead of Markdown — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

A legal document needs structured prose and nothing more, and every control offered is one somebody has to be supported in using.

**Acceptance scenarios**

1. **Given** a compliance editor writing a version, **When** they use the editor's controls, **Then** the wording gains headings, bold, italics, bulleted and numbered lists, links and block quotes without them typing Markdown.
2. **Given** the editor, **When** its controls are inspected, **Then** there is none for an image, an embed, a table, a tag or raw HTML, and none that previews, shows side by side or goes full screen.
3. **Given** a compliance editor who knows Markdown, **When** they type it directly, **Then** it is stored unchanged, because the stored wording is ordinary Markdown either way.
4. **Given** every control the editor offers, **When** its output is published, **Then** none of it is stripped, because the controls and the allow list applied at publication agree.
5. **Given** the editor in the admin, **When** the page loads, **Then** every control has its own icon and the page makes no request to any other host.

### US-2 — A developer changes the controls the editor offers — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a subclass of `MarkdownEditorWidget` with a different `TOOLBAR`, **When** a form uses it, **Then** the editor offers exactly the controls that subclass declares, in its order.
2. **Given** a control added to the toolbar, **When** the developer reads the documentation, **Then** it says the control needs an icon rule in `markdown-editor.css` and that `MarkdownRenderer.allowed_tags` must allow what it produces, or its output vanishes at publication.

### US-3 — A compliance editor keeps a draft private until it is published — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

Any compliance editor can change any draft. What a draft has is privacy, not an owner.

**Acceptance scenarios**

1. **Given** a draft, **When** a compliance editor returns to it days later, **Then** it is as they left it and still fully editable.
2. **Given** a draft, **When** a compliance editor discards it, **Then** it is gone and no other version of the document is affected.
3. **Given** a draft, **When** somebody not signed in, a signed-in person who is not staff, or staff without the permissions to work on documents requests any address the package serves in the admin, **Then** they reach nothing.
4. **Given** a document whose only version is a draft, **When** a visitor looks at the site, **Then** nothing about the document or its draft is visible (FS-004).
5. **Given** several drafts of one document, **When** a compliance editor lists the versions, **Then** every draft is there and each is separately editable.
6. **Given** a published version, **When** its page or the versions list is viewed, **Then** no delete action is offered for it.

### US-4 — A compliance editor reads a draft back as the public will be served it — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a saved draft, **When** a compliance editor opens **Preview** from its page, **Then** they see its wording rendered by the same renderer publication uses, with a link back to the version.
2. **Given** a previewed draft, **When** it is published, **Then** the stored output is what the preview showed.
3. **Given** a draft holding content the allow list strips, **When** it is previewed, **Then** the preview shows it stripped.
4. **Given** a published version, **When** its preview is opened, **Then** it shows the HTML stored at publication, not a fresh rendering.
5. **Given** a preview, **When** somebody without the permission to view versions requests it, **Then** they are refused.
6. **Given** the editor's own inline formatting, **When** it is compared with the preview, **Then** the preview page says on its face that it is what a reader will be served, and the editor offers no preview of its own.

### US-5 — A compliance editor says what changed beside the wording — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a draft, **When** a compliance editor writes a summary beside the wording and saves, **Then** it is kept with the version and can be rewritten while the version is a draft.
2. **Given** a draft with a summary, **When** it is published, **Then** the published version carries that summary; **Given** a draft with none, **Then** the published version carries none.
3. **Given** a published version, **When** anything tries to change its summary by a route that refuses a change to its wording, **Then** it is refused the same way.
4. **Given** a published version, **When** a compliance editor opens it, **Then** its summary is readable in full as plain text, with its line breaks, and there is no editable form.
5. **Given** a draft with a summary, **When** its publication is confirmed, **Then** the confirmation page shows the summary beside the rendering.

### US-6 — A compliance editor who may publish puts a version in force deliberately — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

A compliance editor who holds `publish_version`. Publishing is the one act in the package that cannot be undone, and the screens say so.

**Acceptance scenarios**

1. **Given** a draft's page, **When** a caller holding `publish_version` views it, **Then** it offers **Publish**; **When** a caller without it views it, **Then** no such link is offered.
2. **Given** a caller without `publish_version`, **When** they request the publish address, by GET or POST, **Then** they are refused and the version stays a draft.
3. **Given** a caller holding `publish_version`, **When** they open **Publish**, **Then** a confirmation page names the version, shows the rendering about to go live, and says that once published the wording cannot be changed and a correction is published as another version, and nothing has been published yet.
4. **Given** the confirmation page, **When** the caller follows **Back** instead of posting, **Then** nothing is published and the draft is untouched.
5. **Given** the confirmation page, **When** it is posted, **Then** the version is published, the caller returns to the version's page with a success message, and the signed-in account is recorded as its publisher.
6. **Given** a draft, **When** it is saved, **Then** nothing is published: there is no publish field, checkbox or list action.
7. **Given** a version that renders to nothing, one already published, or one that says exactly what the version in force says, **When** its publication is posted, **Then** the refusal reaches the caller as an error message on the version's page, not as an error page.
8. **Given** a published version, **When** a compliance editor opens it, **Then** they can read it in full and there is no editable form and no save control.
9. **Given** a caller holding `view_version` and `publish_version` and not `change_version`, **When** they publish a draft somebody else wrote, **Then** it is published, and they cannot change its wording.
10. **Given** a published version, **When** its confirmation page is opened again, **Then** it shows the HTML stored at publication.
11. **Given** any text these pages show, **When** it is read, **Then** nothing in it says or implies that publishing makes a site compliant with anything.

### US-7 — A compliance editor sees who published a version — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a version published through the admin, **When** its page is viewed, **Then** **Published by** names the account beside **Published at**.
2. **Given** the versions list, **When** it is read, **Then** each version shows its publisher; **Given** the documents list, **Then** each document shows who published its version in force.
3. **Given** a version whose publisher's account has been removed, **When** it is viewed, **Then** it reads "Account removed"; **Given** one published with nobody recorded, **Then** it reads "Unknown publisher".
4. **Given** the versions list or the documents list with many published versions, **When** either is served, **Then** the number of database queries does not grow with the number of rows.

### US-8 — A compliance editor starts the next version from the one in force — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** the page of a version in force, **When** a compliance editor views it, **Then** it offers **Start the next version**; **Given** a draft's page, **Then** it does not.
2. **Given** **Start the next version**, **When** it is followed, **Then** the add form opens with that document chosen, the wording in force already in the box and the summary empty.
3. **Given** the add form opened for a document with no version in force, **When** it is shown, **Then** the box is empty.
4. **Given** a new version started from the wording in force, **When** it is edited and saved, **Then** the published version it was copied from is unchanged.
5. **Given** the versions list, **When** it is read, **Then** it offers no control to add a version; **Given** a request for the add form that names no document, or names one by an identifier that cannot be one, **Then** it is refused rather than answered with an error page.
6. **Given** the add form, **When** it is shown, **Then** it offers no **Save and add another**.
7. **Given** a draft saying exactly what the version in force says, ignoring line endings and surrounding whitespace, **When** it is saved, **Then** it is saved; **When** it is published, **Then** publication is refused with a message saying so.
8. **Given** a draft repeating the wording of a superseded version, **When** it is published, **Then** it publishes.

### US-9 — A compliance editor starts a new document's first version from the document's page — **delivered**

Delivered in https://github.com/django-mvp/django-mvp-compliance/pull/266

Issue: https://github.com/django-mvp/django-mvp-compliance/issues/236

A document with nothing in force has no version page to start from, so its own page is where its first version begins.

**Acceptance scenarios**

1. **Given** a document with no version in force, **When** a compliance editor opens its page or its narrowed version history, **Then** a control is offered that opens the add form for that document.
2. **Given** that control, **When** it is followed, **Then** the add form opens with the document chosen and the box empty.

### US-10 — A compliance editor finds a document's versions — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a document's page, **When** it has a version in force, **Then** it offers **View current version**, leading to that version's page; **When** it has none, **Then** no such control is offered.
2. **Given** a document's page, **When** it is viewed, **Then** it offers **Version history**, leading to the versions list narrowed to that document.
3. **Given** the versions list, **When** it is read, **Then** each row shows the document, the number or "Draft" where a draft's number would be, the state and when it was published, and the list can be narrowed by document and by state and searched by document name.

### US-11 — A compliance editor reads the documents list — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** the documents list, **When** it is read, **Then** each row shows the name, the kind, whether it is enforced, the version in force linked to its own page, when that version was published, who published it, and how many versions the document has published.
2. **Given** a document that has never published anything, or has only a draft or a pending version, **When** the list is read, **Then** it reads "No version in force", as an ordinary state.
3. **Given** a document with a version in force and a newer draft, **When** the list is read, **Then** the count of published versions counts current and superseded versions and never a draft or a pending version.
4. **Given** the documents list, **When** it shows one document or many, **Then** it costs the same number of database queries.

### US-12 — A compliance editor names a document and settles its slug — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a new document being added, **When** its name is typed, **Then** a slug is suggested from the name and can be edited before saving.
2. **Given** a document with no published version, **When** its slug is edited on its page, **Then** the change is saved.
3. **Given** a document with a published version, **When** its page is opened, **Then** the slug is shown read-only, and a post carrying a different slug leaves it as it was; the name can still be changed.
4. **Given** a declared document (FS-001), **When** its page is opened, **Then** its slug is shown read-only, even with no version, and its name, kind and enforcement can be changed.
5. **Given** a new document, **When** it is given a slug one of the package's own addresses uses, **Then** the add form refuses it (FS-001).

### US-13 — A compliance editor chooses and changes a document's kind — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** the documents list, **When** it is read, **Then** it shows each document's kind.
2. **Given** a new document being added, **When** it is saved, **Then** its kind is the one chosen, or **Agreed to** when nobody chose.
3. **Given** a document with published versions, **When** someone who may publish changes its kind on its page, **Then** the change is saved and no version of it changes.
4. **Given** a document with published versions, **When** someone who may not publish opens its page, **Then** its kind is shown read-only.
5. **Given** a declared document with no version, **When** it is made a notice before its first version is published, **Then** publishing a version never makes it outstanding for anybody (FS-007).

### US-14 — A compliance editor marks whether a document is enforced — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

Whether a document is enforced decides whether a person who has not accepted it is stopped; the rule is FS-008's.

**Acceptance scenarios**

1. **Given** a new document being added, **When** **Enforced** is left as it is shown, **Then** the document is enforced; **When** it is cleared, **Then** it is not.
2. **Given** a document's page, **When** someone who may publish switches **Enforced** off and on again, **Then** each change is saved and no version and no acceptance changes.
3. **Given** the documents list, **When** it is read, **Then** each row shows whether the document is enforced.
4. **Given** a document with a published version, **When** someone who may not publish opens its page, **Then** **Enforced** is shown read-only while it is on, and can be switched on while it is off.
5. **Given** a document with nothing published, **When** someone who may not publish opens its page, **Then** its kind and **Enforced** can both be changed.

### US-15 — A member of staff who manages accounts grants writing and publishing separately — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** the user admin, **When** a version's permissions are listed, **Then** `publish_version` ("Can publish a version") is there beside Django's four.
2. **Given** an account holding every version permission except `publish_version`, **When** it works on a draft, **Then** it can write, preview, save and discard, and cannot publish.
3. **Given** an account holding `delete_version`, **When** it discards a draft, **Then** the draft is gone; **Given** a published version, **Then** nobody can delete it.

## Behaviour

### Where the work happens

- Everything here is in the Django admin, registered by `mvp_compliance/admin.py`: `DocumentAdmin` for documents and `VersionAdmin` for versions. The admin is a different surface from the site, with its own conventions; the requirement that pages look like the rest of the site (FS-004) does not apply.
- Access is Django's own per-model permissions. `view_version` and `change_version` read and write, `add_version` starts a version, `delete_version` discards one, and `publish_version` (declared on `Version.Meta.permissions`) publishes. A request without them reaches nothing: the admin refuses it before any of the package's pages render.
- Every page is translatable: each string in the package goes through Django's translation functions or `{% translate %}`, and the shipped catalog is regenerated from the repository root.

### The editor

- `MarkdownEditorWidget` (`mvp_compliance/widgets.py`) is a `Textarea` that the browser turns into EasyMDE. Its `TOOLBAR` lists seven controls in order: heading (stepping through the levels), bold, italic, bulleted list, numbered list, link and quote. The list travels to the page as `data-toolbar`, beside the marker attribute `data-mvp-compliance-markdown-editor`, and `markdown-editor.js` builds the editor from exactly that list. There is no preview, side-by-side or full-screen control.
- EasyMDE 2.21.0 is vendored under `mvp_compliance/static/mvp_compliance/vendor/easymde/` with its licence and a `VERSION.md` recording the version and each file's hash (ADR 0007). Its stylesheet ships no icons, so `markdown-editor.css` draws each control from an inline SVG; no icon font and no request to another host. The editor fills the width available to it.
- `VersionForm` (`mvp_compliance/forms.py`) posts exactly `document`, `markdown` (with the editor widget) and `summary`. `html`, `number`, `status`, `published_at` and the publisher are never postable.
- The toolbar and the allow list `MarkdownRenderer.allowed_tags` are two statements of one decision: a test asserts that each control's output survives publication and that content outside the allow list is removed.

### Drafts

- A draft can be edited and discarded for as long as it is a draft. Two editors saving the same draft is not solved: the last save wins, as everywhere in the Django admin.
- A published or pending version has no change permission (`VersionAdmin.has_change_permission`), so Django serves its read-only page: values as text, no inputs and no submit row. A published version has no delete permission (`VersionAdmin.has_delete_permission`). Pending is FS-003's.
- A document holding any version, draft or published, refuses deletion through the version's `PROTECT` foreign key (ADR 0002); a document holding only drafts is removed by discarding them first.

### The preview and the confirmation

- `VersionAdmin.preview_view` serves `admin/mvp_compliance/version/preview.html` at the URL name `admin:mvp_compliance_version_preview`, to a caller with view permission on the version. It shows `VersionAdmin.output_for(version)`: a fresh rendering through `get_renderer()` of a draft's stored Markdown, and the stored `html` of a published version (Article XII). The preview reads what is saved, never the editor's unsaved text: save, then preview.
- `VersionAdmin.publish_view` serves `admin/mvp_compliance/version/publish_confirmation.html` at `admin:mvp_compliance_version_publish`, behind `publish_version`. A GET shows the version, the explanation, the summary when there is one and `output_for(version)`. A GET or POST on a version that is already published is answered with a redirect to the version's page and an error message, and a caller who holds only `publish_version` and may not view the version is refused with 403 whatever the id. A POST calls `Version.publish(publisher=request.user)`, reports a `PublishError` as an error message, and redirects to the version's page with "Version … of … is now published." on success.
- The change form template `admin/mvp_compliance/version/change_form.html` adds **Preview** to every saved version's object tools, **Publish** to an unpublished one for a caller holding `publish_version`, and **Start the next version** to the version in force. **Lock for translation** and **Return to draft** are FS-003's.

### Publication refusals

- `Version.publish()` refuses, with `PublishError`, a version already published, one whose rendered output is empty once whitespace is stripped, and one that says exactly what the version in force says (`same_wording`, which ignores carriage returns and surrounding whitespace). The duplicate check runs under the lock that holds one version in force, so a draft is judged against what is in force when it is published, not when it was written; restoring a superseded wording is allowed. The rules are FS-001's; this surface only turns them into a message.

### Starting a version

- A version is only added from a document: `VersionAdmin.has_add_permission` is false unless the query string's `document` names an existing document (`VersionAdmin.document_from`, which treats an identifier that cannot be one as no document). The versions list therefore offers no add control, and a bare request for the add form is refused.
- `VersionAdmin.get_changeform_initial_data` puts the wording of the version in force into the new form; the summary starts empty. `VersionAdmin.render_change_form` hides **Save and add another**, whose redirect would drop the query string naming the document.
- No page offers a way to add the first version of a document that has nothing in force (US-9, not built).

### The document's form and the documents list

- `DocumentAdmin` builds its form from every editable field: name, slug, kind and enforced. `prepopulated_fields` suggests the slug from the name. `DocumentAdmin.get_readonly_fields` makes the slug read-only for a declared document (`declared_documents()`) or one with a published version, and `DocumentAdmin.get_prepopulated_fields` then drops the suggestion, since a read-only field is not on the form.
- The kind is a select defaulting to **Agreed to**; **Enforced** is a checkbox shown on. On a document with nothing published both need only the document change permission. Once a version is published, `DocumentAdmin.get_readonly_fields` shows the kind read-only, and **Enforced** read-only while it is on, to anyone without `publish_version` (ADR 0033). Neither touches a version or an acceptance. What a change of kind does to what is outstanding is FS-007's; what enforcement does is FS-008's.
- `DocumentAdmin.list_display` shows name, kind, enforced, `current_version` (a link to the version in force, or "No version in force"), `in_force_since`, `published_by` and `published_version_count`, and the list searches by name. `DocumentAdmin.get_queryset` annotates the published count and prefetches every version in force with its publisher in one query (#39).
- The document page's template `admin/mvp_compliance/document/change_form.html` adds **View current version** when one is in force and **Version history**, the versions list filtered with `document__id__exact`.
- `VersionAdmin` lists document, `version_number` ("Draft" until published), status, published at and `published_by`, filters by document, status and the translation filter (FS-003), searches by document name, and orders by document, then newest publication first with drafts on top.

## Decisions

Full reasoning, rejected alternatives and history: [decisions.md](decisions.md). Research: [research.md](research.md).

- **The surface is the Django admin**, not a bespoke editor at its own addresses.
- **The editor is EasyMDE, vendored**, with a toolbar declared as data that stops at structured prose and agrees with the allow list (ADR 0007). Its icons are the package's own inline SVGs.
- **The editor's inline display is not the preview.** The preview is the real rendering of the stored row; a published version's preview and confirmation read its stored HTML.
- **Writing and publishing are two permissions**, the second a model permission, `publish_version`. Publishing without writing is a coherent arrangement.
- **A published version offers no editable form**, rather than a disabled or refused one.
- **Every refusal at publication reaches the author as a message.**
- **A version identical to the one in force is refused at publication, not at save**, and two wordings are the same when they read the same.
- **A version is only added from a document**, named in the query string and checked before it is used.
- **Concurrent editing of a draft is not solved**; the last save wins.
- **On a published document, changing the kind or switching enforcement off needs `publish_version`** (ADR 0033); switching enforcement on, and either on a document with nothing published, needs only the change permission.
- **A summary is optional plain text, frozen with the wording.**

## Out of scope

- The model rules this surface calls on: states, immutability, rendering and the allow list, numbering, the publisher kept on a version, the kind, the slug rules, reserved slugs and declared documents: FS-001.
- Locking a version for translation, returning it to draft, translations and their admin, the translation filter on the versions list: FS-003.
- The public pages a visitor reads: FS-004. Comparing two versions: FS-005.
- Telling anybody that a publication happened, `version_published` and the ready-made emails: FS-006.
- What a change of kind does to the record of acceptances and to what is outstanding: FS-007.
- What enforcement does, the site-wide check and the agree page, where a person sees a version's summary: FS-008.
- The admin page that produces everything held about a person: FS-010.
- Replacing the package's templates in a project: FS-014. The demo's seeded documents: FS-015.
- A bespoke editing surface outside the admin, and solving two people editing one draft at once: not part of the package.

## Code

- `mvp_compliance/admin.py` (`DocumentAdmin`: `list_display`, `prepopulated_fields`, `get_readonly_fields`, `get_prepopulated_fields`, `get_queryset`, `version_in_force`, `current_version`, `in_force_since`, `published_by`, `published_version_count`; `VersionAdmin`: `form`, `readonly_fields`, `list_display`, `list_filter`, `ordering`, `version_number`, `published_by`, `has_delete_permission`, `has_change_permission`, `has_add_permission`, `render_change_form`, `get_changeform_initial_data`, `document_from`, `get_urls`, `output_for`, `row_page`, `preview_view`, `publish_view`; URL names `admin:mvp_compliance_version_preview`, `admin:mvp_compliance_version_publish`)
- `mvp_compliance/forms.py` (`VersionForm`), `mvp_compliance/widgets.py` (`MarkdownEditorWidget`, `MarkdownEditorWidget.TOOLBAR`)
- `mvp_compliance/models.py` (`Version.Meta.permissions` `publish_version`, `Version.publish`, `same_wording`, `Version.publisher_display`, `Document.Kind`, `Document.enforced`, `declared_documents`), `mvp_compliance/exceptions.py` (`PublishError`)
- `mvp_compliance/templates/admin/mvp_compliance/version/change_form.html`, `version/preview.html`, `version/publish_confirmation.html`, `document/change_form.html`
- `mvp_compliance/static/mvp_compliance/markdown-editor.js`, `markdown-editor.css`, `vendor/easymde/` (`easymde.min.js`, `easymde.min.css`, `LICENSE`, `VERSION.md`)
- `mvp_compliance/locale/en/LC_MESSAGES/django.po`
- Docs: `docs/authoring.md`, `README.md` (Writing a version, Permissions, Publishing), `CONTEXT.md` (**Compliance editor**, **Draft**, **Summary**, **Publisher**, **Enforcement**), `CONSTITUTION.md` Articles XII and XIII, and `docs/adr/0002-document-deletion-is-refused-by-the-foreign-key.md`, `0007-the-markdown-editor-is-vendored.md`, `0023-enforcement-is-set-on-the-document-and-a-new-document-is-enforced.md`
