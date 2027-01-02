# FS-009: What a person agreed to, in the account area

**Serves**: G8 (A signed-in person can see what they have agreed to and what they chose), G2 (What a person agreed to can be produced later, exactly as they saw it)

A signed-in person finds, in the account area django-mvp provides, every document they have agreed to: one entry per document people agree to, with each version of it they accepted, newest published first, its number, whether it is in force or has been replaced, and the day they accepted it. Each version links to that version's own page, so the person can read again exactly the wording they accepted. Where a newer version is in force that they have not accepted, the entry says so and links to the version in force and to the comparison of the newest version they accepted with it. The page is read-only, reads only the account that is signed in, and writes nothing. It sits in the account area's menu under a "Privacy" heading of the package's own, which also holds the entries for a person's copy of their data and for deleting their account. A developer gets the page and its entry by mounting both the account area and the package's pages, with no setting; a project that mounts only one of them, or neither, keeps working, with no entry and no link that leads nowhere. Notices are never listed, documents the person never agreed to are not listed, and asking a person to agree is FS-008.

## User stories

### US-1 — A signed-in person sees each document they agreed to, the versions they accepted and when — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a signed-in person who accepted one version of one document, **When** they open the page, **Then** it lists that document with that version's number and the day of the acceptance.
2. **Given** a person who accepted three versions of the same document, **When** they open the page, **Then** the document appears once, with all three versions under it, the most recently published first.
3. **Given** a person who accepted versions 2025.1 and 2026.2 of a document and never 2026.1, **When** they open the page, **Then** the entry lists the two they accepted and nothing else.
4. **Given** a person who accepted versions of several documents, **When** they open the page, **Then** the documents are listed in alphabetical order of their present names.
5. **Given** a listed version that is in force, **When** the person follows it, **Then** they reach the document's page showing that version; **given** a listed version that has been superseded, **When** they follow it, **Then** they reach the page of that superseded version and not of the one in force, showing the wording stored when it was published.
6. **Given** a listed version, **When** the entry is read, **Then** it shows whether that version is in force or has been replaced.
7. **Given** a document renamed after the person accepted a version of it, **When** they open the page, **Then** the entry carries the document's present name, escaped if it contains anything that looks like markup.
8. **Given** a person who accepted more than four versions of one document, **When** they open the page, **Then** the three most recently published are shown, the others are on the page in a part the person opens in place, and that part shows how many versions it holds.
9. **Given** a person who accepted four versions of one document or fewer, **When** they open the page, **Then** all of them are shown and nothing is folded away.
10. **Given** a person who accepted a version of a document that is now a notice, **When** they open the page, **Then** that document is not listed; **When** the document is made one people agree to again, **Then** it returns with the same acceptances.
11. **Given** a document with a version in force that the person has never accepted any version of, **When** they open the page, **Then** that document is not listed.
12. **Given** a person with no acceptances, **When** they open the page, **Then** it loads, lists nothing, and shows that there is nothing to show yet.
13. **Given** two people who accepted different documents, **When** either opens the page, including one after the other in the same browser, **Then** each sees only their own acceptances.
14. **Given** a member of staff, **When** they open the page, **Then** they see their own acceptances and nobody else's.
15. **Given** the page's address with anything added to its path, or with a value in the query string naming another person, **When** it is requested, **Then** the path answers "not found" and the query string changes nothing: the page reads only who is signed in.
16. **Given** a visitor who is not signed in, **When** they request the page, **Then** they are sent to the project's sign-in page and shown no record.
17. **Given** a person opening the page, **When** it is served, **Then** nothing is written: no acceptance, no record of anybody producing their records, and no change to any document or version; a `POST` to it is refused and records nothing.
18. **Given** a person with one acceptance and a person with fifty across ten documents, **When** each opens the page, **Then** it costs the same number of database queries.
19. **Given** the page as rendered, its title, trail and menu entry included, **When** it is read, **Then** nothing on it says the site or the person is compliant or names a regulation, and every string it shows is in the package's English catalog.

### US-2 — A signed-in person is told a newer version is in force, and can read it or see what changed — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a person whose newest accepted version of a document has been superseded, **When** they open the page, **Then** that document's entry states that a newer version is in force that they have not agreed to, with its number and the day it came into force.
2. **Given** that entry, **When** it is read, **Then** it links to the document's plain address, which shows the version in force, and to the comparison of the newest version the person accepted with the version in force (FS-005).
3. **Given** a person who accepted versions 1 and 2 of a document while version 4 is in force, **When** the comparison is offered, **Then** it compares version 2 with version 4, never version 1 and never version 3.
4. **Given** a person who accepted versions in an order other than their publication, **When** the comparison is offered, **Then** it starts from the most recently published version they accepted, not the one they accepted last.
5. **Given** a person who accepted the version in force of a document, with or without earlier ones, **When** they open the page, **Then** that document's entry carries no such statement and no link to a comparison.
6. **Given** two listed documents, one behind and one accepted at the version in force, **When** the page is read, **Then** each is judged on its own versions, and another person's acceptance of the version in force counts for nothing.
7. **Given** an entry that states a newer version is in force, **When** the person looks for a way to accept it on this page, **Then** there is none, and the page holds no form of any kind.
8. **Given** a version published after the person last opened the page, **When** they open it again, **Then** the entry now carries the statement and the comparison, with nothing done by the person or the project in between.
9. **Given** a comparison opened from this page, **When** it is shown, **Then** it is the same comparison, at the same address, that any visitor reaches for those two versions.
10. **Given** one document behind the version in force and five, **When** the page is served, **Then** the number of database queries is the same.

### US-3 — A signed-in person reaches the list from the account area's menu — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a signed-in person anywhere in the account area, **When** they look at its menu, **Then** a "Privacy" heading holds an entry leading to the list.
2. **Given** the person on the list, **When** the page is drawn, **Then** it is drawn as part of the account area, with the account area's menu, and the entry is marked as the current one; its trail is the account area, then the list.
3. **Given** the package's entries in the account area's menu, **When** the menu is drawn, **Then** every one of them is under the "Privacy" heading and none sits outside it.

### US-4 — A developer gets the list by mounting the account area and the package's pages, and loses nothing by leaving either out — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a project that mounts both django-mvp's URLs, for the account area, and the package's URLs, **When** a signed-in person opens the account area, **Then** the entry and the page are there with no setting changed, at `<prefix>/agreed/`, the URL name `mvp_compliance:agreed`.
2. **Given** a project that does not mount the account area, **When** it starts and serves document pages, **Then** its system checks pass, nothing fails, and no page links to the list.
3. **Given** that project, **When** anyone requests the list's address, signed in or not, **Then** the response is "not found", and a visitor who is not signed in is not sent to sign in for a page that is not there.
4. **Given** a project that does not mount the package's pages, **When** a signed-in person opens the account area, **Then** its landing page answers, its menu has no entry for the list and no "Privacy" heading, and nothing fails.
5. **Given** a document created from code with the slug `agreed`, **When** the list's address is requested, **Then** it answers with the list, never with the document.
6. **Given** an entry the package puts under the "Privacy" heading for a page it mounts only under a condition, **When** the menu is drawn on a site that does not meet the condition, **Then** the entry is absent and the menu logs no failure to reach it.

### US-5 — A developer changes how many versions are shown before the rest are folded away — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a project that subclasses `AgreedDocumentsView`, sets `shown_first`, and mounts the subclass at its own address, **When** a person who accepted more than `shown_first` plus one versions of a document opens it, **Then** that many are shown and the rest are folded away.
2. **Given** that subclass, **When** a person accepted `shown_first` plus one versions or fewer, **Then** every version is shown, so a single version is never folded on its own.

## Behaviour

### What the page lists

`AgreedDocumentsView` reads the signed-in person's acceptances with `Acceptance.objects.for_person(request.user).of_agreed_documents()`: only documents people agree to, each acceptance with its version and document loaded, ordered by the document's present name and then by publication, newest first. A notice is left out by its kind, so its acceptances return if it is made a document people agree to again (FS-001, FS-007). A document the person never accepted, and a version of a listed document they never accepted, are not shown. `get_entries()` groups the acceptances into one entry per document, each with `document`, the acceptances `shown`, the ones folded into `earlier`, and `newer` and `since` (below). Each row of `_agreed_version_rows.html` is the version's number, linking to `mvp_compliance:document` with `?version=<number>` (FS-004), a badge saying "In force" for the version in force and "Replaced" otherwise, and the day of the acceptance in a `<time>` element. A person with no acceptances sees django-mvp's empty state.

### The fold

A document with more than `shown_first + 1` accepted versions shows the first `shown_first` (three, a class attribute on the view, no setting) and holds the rest in a `<details>` element whose summary counts them. With `shown_first + 1` or fewer, all are shown, so a fold always holds at least two.

### A newer version in force

The versions in force of the listed documents are read in one more query, `Version.objects.current().filter(document__in=...)`; a person with no acceptances costs no such query. When none of the person's acceptances of a document is of its version in force, `newer` is that version and `since` the most recently published version they accepted. The card then opens with a warning alert stating that a newer version, with its number and the day it came into force, is in force and that the person has not agreed to it, and two buttons on their own line under the text: "See what's changed", to `mvp_compliance:comparison` with `from` the `since` number and `to` the `newer` number (FS-005), and "Read v<number>", to the document's plain address. The link to a comparison is worded the same as everywhere else in the package. The page is read on every request, so a version published since the last visit shows at once. The page holds no form: it offers no way to accept a version and no way to change, withdraw or delete an acceptance. Asking the person to agree is FS-008.

### Whose records, and what it writes

The page needs a signed-in person (`LoginRequiredMixin`) and sends anyone else to `LOGIN_URL`; a project that mounts django-mvp's account area sets `LOGIN_URL = "account_login"`, as django-mvp documents. It reads only `request.user`, through the same identity the acceptances were written under, and takes nothing from the address that could name a person, so a member of staff sees their own acceptances; other people's records are produced only on the admin page behind its own permission (FS-010). It answers `GET` and `HEAD` only and writes nothing, not even a record that somebody looked, because nothing is produced about the person for anybody else. The two queries do not grow with the number of documents, versions or acceptances. A person stopped by the site-wide agreement check can still open this page (FS-008).

### In the account area

The page extends django-mvp's `mvp/account/base.html` and fills `account.content`, titled "Documents you agreed to" with a lead under the title, and its trail is "Account Center", then the page. It is drawn as part of the account area because `AccountCenterMenu` marks its entry current: an entry declared with a `view_name` is selected by the request's resolved view name. `mvp_compliance/menus.py` appends to `AccountCenterMenu` one `MenuGroup` named `privacy`, labelled "Privacy", holding the "Documents you agreed to" entry (`agreed-documents`, view name `mvp_compliance:agreed`, icon `document`), then the "Your data" entry (FS-012) and the "Delete account" entry (FS-013). An entry whose address does not resolve is dropped when the menu is processed, and a heading left with nothing under it is not drawn. "Your data" and "Delete account" carry the same conditions their pages are mounted under as their checks, so the menu never tries to reach a page that is not there and logs nothing about it. The package names neither of the project's own menus, `AppMenu` and `MobileFooterMenu` (ADR 0020, FS-004).

### What a project mounts

The page exists when a project mounts both the package's URLs, for the page, and django-mvp's, for the account area. The list's address, `agreed/`, is a fixed route listed ahead of the document slug route, so it never answers with a document, and the slug `agreed` is reserved (FS-001). `AgreedDocumentsView.dispatch()` answers "not found" when the name `account-center` does not reverse, before the sign-in check, so in a project without the account area the address is "not found" for everyone. Without the package's URLs the entry does not resolve and is dropped. No setting is involved either way.

### Wording

Every string the page and its menu entry show is translatable and is in the package's English catalog, and none states or implies that the site or the person is compliant. The entry's label, "Documents you agreed to", is the page's own title, so the menu and the page use the same words; in the code and the vocabulary the record is an acceptance.

## Decisions

Full reasoning, rejected alternatives and history: [decisions.md](decisions.md). Research: [research.md](research.md). The maintainer's notes on the prototype: [planning-notes.md](planning-notes.md).

- **One entry per document, with the accepted versions under it**, not one line per acceptance: whether a newer version is in force is a fact about the document.
- **A notice is not listed**, following the rule that a page describes a document as it now stands; its acceptances are untouched and return with the kind.
- **Versions newest published first; documents in name order**, the same order as the list of documents on a document page.
- **The comparison offered starts from the newest version the person accepted**, which is the last wording they agreed to.
- **The page exists only when both the account area and the package's pages are mounted**; with either missing it is absent and nothing else changes. Whether the area is mounted is whether `account-center` reverses (ADR 0020).
- **The package adds to the account area's menu and to none of the project's** (ADR 0020).
- **The address is `agreed/`, ahead of the slug route, and the slug is reserved** by a field validator (FS-001).
- **Three versions shown before the fold**, as a class attribute rather than a setting.
- **Reading one's own list writes nothing.**
- **Links to a comparison are worded the same everywhere**, with no version numbers.

## Out of scope

- The reserved slugs and the validator that refuses them: FS-001.
- A document's page, the version a listed version links to, and the list of documents beside the wording: FS-004.
- The comparison page itself: FS-005.
- The acceptance record, what is outstanding, and records outliving an account: FS-007.
- Asking a signed-in person to agree, the site-wide check, and which pages it keeps reachable: FS-008.
- Producing everything held about a person, for staff: FS-010.
- The "Your data" page and its menu entry: FS-012. The "Delete account" page and its menu entry: FS-013.
- Replacing the page's template, and what it receives: FS-014.
- What a person chose about cookies, the other half of roadmap item R9, which depends on cookie consent (R8): roadmap items with no spec yet.
- Documents a person has never agreed to, and telling them what they still have to accept: FS-008.

## Code

- `mvp_compliance/views.py` (`AgreedDocumentsView`, `AgreedDocumentsView.shown_first`, `page_title`, `page_lead`, `dispatch`, `get_breadcrumbs`, `get_context_data`, `get_entries`)
- `mvp_compliance/urls.py` (URL name `agreed`, route `agreed/` ahead of the slug route)
- `mvp_compliance/menus.py` (`AccountCenterMenu.append`, `MenuGroup` `privacy`, `MenuItem` `agreed-documents`)
- `mvp_compliance/templates/mvp_compliance/agreed_documents.html` (block `account.content`; `c-card`, `c-alert`, `c-mvp.page.list.empty`, `<details>`), `mvp_compliance/templates/mvp_compliance/_agreed_version_rows.html` (`c-badge`)
- `mvp_compliance/models.py` (`AcceptanceQuerySet.of_agreed_documents`, `AcceptanceManager.of_agreed_documents`, `AcceptanceManager.for_person`, `VersionQuerySet.current`, `Document.RESERVED_SLUGS`)
- `mvp_compliance/locale/en/LC_MESSAGES/django.po`
- `pyproject.toml` (`django-flex-menus`, a direct dependency for `MenuItem`)
- Docs: `docs/pages.md` (Mounting the addresses, What a person has agreed to, The menu), `README.md`, `CONTEXT.md` (**Acceptance**, **Notice**, **Superseded**), and `docs/adr/0020-the-package-adds-to-the-account-areas-menu-and-to-none-of-the-projects.md`
