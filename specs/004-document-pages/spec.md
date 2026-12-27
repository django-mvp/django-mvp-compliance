# FS-004: Documents as pages of the site

**Serves**: G1 (A legal document is reworded and published without touching the repository or waiting for a deploy), G2 (What a person agreed to can be produced later, exactly as they saw it), G5 (The pages look and behave like the rest of the site without the project writing templates), G8 (A signed-in person can see what they have agreed to and what they chose)

Every document with a version in force is a page of the host site that anyone can read, signed in or not. A visitor follows a link, usually from the site's footer, to the document's address, `<prefix>/<slug>/`, and reads the version in force: the HTML stored when it was published, under the document's name and a line giving the version's number and the day it came into force. The same address with `?version=<number>` shows any published version, current or superseded, for good, so a person can go back and read exactly the wording they agreed to; a superseded version says it was replaced and leads to the version in force. A version switcher lists every published version, and a list of the site's documents sits beside the wording. A signed-in person who agreed to the version shown sees the day they agreed. Drafts are never shown, to anyone. A developer mounts the package's addresses under a prefix of their choosing and links to a document by its URL name, and the pages take their layout, navigation and theme from the django-mvp shell with no template written by the project. The slug and when it is fixed are FS-001, comparing two versions is FS-005, and replacing a page's template is FS-014.

## User stories

### US-1 — A visitor reads the version of a document in force at the document's address — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a document with a version in force, **When** a visitor who is not signed in opens the document's address, **Then** the page shows that version's wording.
2. **Given** that page, **When** it is read, **Then** it names the document and, under the name, shows the version as `v<number> - <date>`, the date being the day the version came into force.
3. **Given** that page, **When** it is served, **Then** the wording is the HTML stored at publication, byte for byte, and no Markdown is rendered while it is served.
4. **Given** a project using the django-mvp shell that has written no templates for this package, **When** the page is served, **Then** it carries the shell's layout, navigation and theme.
5. **Given** a document whose version in force is replaced by a newly published one, **When** the same address is opened again, **Then** it shows the new version.
6. **Given** a document that has only drafts, or no version at all, **When** its address is opened by anyone, signed in or not, staff included, **Then** the response is "not found".
7. **Given** an address naming no document, **When** it is opened by anyone, staff included, **Then** the response is "not found".
8. **Given** a document whose name contains characters that look like markup, **When** its page is read, **Then** the name is shown as written, escaped, never as markup.
9. **Given** the page, **When** it is read by anyone, staff included, **Then** it holds no link or button to edit or delete the document.
10. **Given** a document with many published versions, **When** its page is served, **Then** the number of database queries is the same as for a document with few.
11. **Given** any page of a document, **When** it is read, **Then** nothing on it says the site is compliant or names a regulation.

### US-2 — A visitor reads any published version of a document, and is told when it has been replaced — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a published version, current or superseded, **When** a visitor who is not signed in opens the document's page with `?version=` and its number, **Then** the page shows that version's stored HTML.
2. **Given** the version in force, **When** it is opened with `?version=` and its number, **Then** the page shows the same wording as the document's plain address, with no replaced notice.
3. **Given** a version that is later superseded, **When** its `?version=` address is opened afterwards, **Then** it shows the same wording as before.
4. **Given** a superseded version shown that way, **When** it is read, **Then** one alert row above the wording carries an icon, a message that the version has been replaced with the dates it was in force, and, at the end of the row, a "See what's changed" button leading to its comparison with the version in force (FS-005) and a "View current version" button leading to the document's plain address.
5. **Given** a superseded version opened after the version that replaced it has itself been replaced, **When** "View current version" is followed, **Then** it leads to the document's page, which shows whatever is in force now.
6. **Given** a `?version=` value that is not a published version of this document (a draft's would-be number, another document's number, a number never published, or anything malformed), **When** it is opened by anyone, staff included, **Then** the response is "not found".
7. **Given** a document's page, **When** it is opened with and without `?version=`, **Then** the number of database queries is the same.
8. **Given** a site shown in another language than English, **When** a superseded version's page is opened, **Then** the replaced notice is in the active language.

### US-3 — A visitor finds a document's earlier versions in the version switcher — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a document's page, showing any version, **When** it is read, **Then** a version switcher among the page's actions lists every published version, newest first, each as `v<number> - <date>` linking to the same page with `?version=` and its number, and marks the version being shown.
2. **Given** no `?version=`, **When** the page is read, **Then** the switcher marks the version in force.
3. **Given** a document with a single published version, **When** its page is read, **Then** the switcher is still there, listing that one version.
4. **Given** the switcher, **When** it is drawn, **Then** it is a primary button labelled with the version shown, with a dropdown caret.
5. **Given** a document that has drafts as well as published versions, **When** the switcher is opened, **Then** no draft appears.

### US-4 — A visitor moves between a site's documents from the list beside the wording — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** documents with a version in force and documents with only drafts or with none, **When** any document page is opened, with or without `?version=`, **Then** the list beside the wording shows every document that has a version in force, in alphabetical order, each linking to its page, and no other document.
2. **Given** that list, **When** it is read, **Then** the document being shown is marked as the current one, and no other.
3. **Given** a narrow screen, **When** the page is read, **Then** a "Documents" button among the page's actions opens the panel holding the list.
4. **Given** many documents with a version in force, **When** a document page is served, **Then** the number of database queries is the same as with few.

### US-5 — A signed-in person sees on a document's page the day they agreed to the version shown — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a signed-in person who accepted the version shown, **When** they open its page, **Then** the line under the name continues `· Agreed on <date>` with the day of their acceptance.
2. **Given** a superseded version the person accepted, **When** they open its `?version=` address, **Then** the line carries their acceptance in the same format.
3. **Given** a signed-in person who has not accepted the version shown, including one who accepted another version of the same document, **When** they open its page, **Then** the line shows the version and its date only.
4. **Given** another person's acceptance of the version shown, **When** a signed-in person opens its page, **Then** that acceptance is not shown.
5. **Given** a person with many acceptances and a document with many versions, **When** the page is served, **Then** the number of database queries does not grow with either, and a visitor who is not signed in costs no query for acceptances at all.

### US-6 — A developer mounts the pages and links to a document from the project's templates — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a project that includes `mvp_compliance.urls` under a prefix, **When** a document with a version in force is requested at `<prefix>/<slug>/`, **Then** its page answers, and the links between the package's pages resolve under that prefix.
2. **Given** a template in the project, **When** it links with `{% url 'mvp_compliance:document' '<slug>' %}`, **Then** the link opens that document's page.
3. **Given** the mount's own address, `<prefix>/`, **When** it is opened, **Then** the response is "not found": there is no page listing every document.
4. **Given** the project's own menus, **When** every page of a document is served, **Then** the menus are unchanged, and no module of the package names `AppMenu` or `MobileFooterMenu`.
5. **Given** the package, **When** it is installed, **Then** `mvp_compliance.urls` exists and its application namespace is `mvp_compliance`.
6. **Given** the package's page templates, **When** `makemessages` runs over the package, **Then** every string the pages show is in the English catalog, and no string says a site is compliant or names a regulation.

## Behaviour

### The address

`mvp_compliance/urls.py` is one set of addresses, namespaced `mvp_compliance`, that the project mounts under a prefix of its choosing, such as `path("legal/", include("mvp_compliance.urls"))`. A document's page is `mvp_compliance:document`, `<prefix>/<slug>/`, served by `DocumentView`. The fixed addresses of the agree page, the list in the account area, the copy and account deletion are listed ahead of the slug route, so they never answer with a document (FS-001's reserved slugs), and the comparison is `<prefix>/<slug>/compare/` (FS-005). The mount's root has no page. A project links to a document by its URL name, from a footer or anywhere else, and a declared document can be linked before anything is published: its address answers "not found" until a version is in force, then shows it (FS-001). Rendering any django-mvp page needs the `FLEX_MENUS` renderers django-mvp documents for its install; that is the project's settings, not the package's.

### What the page shows

`DocumentView` reads the document from `Document.objects.in_force()`, so a document with only drafts, only a pending version (FS-003) or no version at all is "not found". `get_version()` reads the document's published versions once with `with_replaced_at()` (FS-001) and picks the one named by `?version=`, or the version in force when there is no parameter; a value that names no published version of the document is "not found" for everybody. The title is the document's name and the breadcrumb trail is that name alone, with or without `?version=`. The lead under the name is `v<number> - <date>`, the day the version was published in the project's date format, built by `VersionLeadMixin.get_page_lead()`. The wording is the version's stored `html`, written out as stored inside `prose max-w-none`; nothing renders Markdown while the page is served, so what the configured renderer allowed at publication is what the page serves. `DocumentView.directory` is empty, so the shell draws no link to edit or delete. Drafts are previewed in the admin (FS-002), never here.

### A superseded version

A version whose `replaced_at` is set carries one warning alert above the wording: "This version has been replaced. It was in force from <date> to <date>.", where the first date is its publication and the second the publication of the next version, with a "See what's changed" button to its comparison with the version in force and a "View current version" button to the document's plain address. The version in force has no alert, whether reached with no parameter or with its own number.

### The version switcher

Among the page's actions, a `c-mvp.dropdown` drawn as a primary button labelled `v<number>` of the version shown lists every published version newest first, each `v<number> - <date>` linking to `?version=<number>`, the version shown marked with `menu-active` and `aria-current="page"`. It is there for a single published version too. Beside it, when the document has more than one published version, a "See what's changed" dropdown leads to comparisons (FS-005).

### The list of documents

`page.side` holds django-mvp's side panel, titled "Documents", listing every document with a version in force in name order, each linking to its page, the one shown marked. From the `lg` breakpoint it is a column on the left that sticks under the shell's header; below it, it is a drawer opened by the "Documents" button among the page's actions. A notice is listed like any other document (FS-001). The list is the same with or without `?version=`.

### The line for a signed-in person

When the visitor is signed in and accepted the version shown, `VersionLeadMixin.get_page_lead()` adds `· Agreed on <date>` with the day of the acceptance, read with `Acceptance.objects.for_person()`. A visitor who is not signed in costs no acceptance query. A notice's line never carries it (FS-001). A project view that shows a version and wants the same line mixes `VersionLeadMixin` in ahead of the django-mvp detail view and defines `get_version()`.

### Shell, language and wording

`mvp_compliance/document_detail.html` extends django-mvp's `page_view.html` and fills `page.side`, `page.actions` and `page.content`, so the page takes the shell's layout, navigation and theme with no template written by the project. Every string on the page is translatable and the page renders in the language active when it is requested; the package ships an English catalog. No string says a site is compliant or names a regulation. The package adds nothing to the project's own menus; its entries in the account area's menu are FS-009's.

## Decisions

Full reasoning, rejected alternatives and history: [decisions.md](decisions.md). Research: [research.md](research.md).

- **One canonical page per document**: the plain address shows the version in force and `?version=<number>` any published version; there is no separate page for a version, for a document's versions, or for every document.
- **A document's address comes from its slug**, fixed once a version is published (ADR 0019, FS-001), so a footer link keeps working when the document is renamed.
- **The page serves the HTML stored at publication** and never renders Markdown.
- **Drafts are never shown on a public page**, even to staff; a page that differs by who is signed in makes "what does the site say today" harder to answer.
- **A superseded version's notice leads to the document's page**, which always shows the version in force, rather than to the version that replaced it.
- **The list of documents is a column of its own beside the wording**, and leaves out a document with nothing in force, whose page would be "not found".
- **The package adds nothing to the project's menus** (ADR 0020); where the links go is the project's decision.

## Out of scope

- The slug: its form, uniqueness, when it is fixed, a declared document's slug and the reserved slugs: FS-001. A notice's page: FS-001.
- The slug suggested from the name and shown read-only in the admin, and previewing a draft: FS-002.
- A pending version, and serving a translation to a reader: FS-003 and issue https://github.com/django-mvp/django-mvp-compliance/issues/156.
- Comparing two versions, the "See what's changed" dropdown and the comparison page: FS-005.
- The email about a new version, which links to these pages: FS-006.
- Asking a signed-in person to agree, and stopping them until they do: FS-008.
- The account area's list of what a person agreed to, and the package's entries in the account area's menu: FS-009.
- Replacing the page's template, and what it is given: FS-014.
- A second look at the page's design: issue https://github.com/django-mvp/django-mvp-compliance/issues/71.

## Code

- `mvp_compliance/views.py` (`DocumentView`, `DocumentView.get_queryset`, `get_context_data`, `get_version`, `get_page_title`, `get_breadcrumbs`, `DocumentView.directory`; `VersionLeadMixin`, `VersionLeadMixin.get_version`, `get_page_lead`)
- `mvp_compliance/urls.py` (`app_name = "mvp_compliance"`, URL name `document`, the fixed routes ahead of it)
- `mvp_compliance/templates/mvp_compliance/document_detail.html` (blocks `page.side`, `page.actions`, `page.content`; `c-mvp.page.side`, `c-mvp.page.side.toggle`, `c-mvp.dropdown`, `c-alert`)
- `mvp_compliance/models.py` (`DocumentQuerySet.in_force`, `VersionQuerySet.published`, `VersionQuerySet.with_replaced_at`, `AcceptanceManager.for_person`)
- `mvp_compliance/locale/en/LC_MESSAGES/django.po`
- Docs: `docs/pages.md` (Mounting the addresses, The address, What a visitor sees, The version switcher, A superseded version, When the page is "not found"), `README.md`, `CONTEXT.md` (**Slug**, **Version**, **Superseded**, **Visitor**, **Host project**), and `docs/adr/0019-a-documents-address-is-fixed-once-a-version-is-published.md`, `0020-the-package-adds-to-the-account-areas-menu-and-to-none-of-the-projects.md`
