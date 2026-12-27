# FS-010: Producing everything held about a person

**Serves**: G2 (What a person agreed to can be produced later, exactly as they saw it)

The record earns its keep the day somebody asks for it, usually in a complaint, a dispute or a request with a deadline, and the answer has to be what the person accepted, when, and the exact wording they were shown at the time. A member of staff fielding such a request opens **Everything held about a person** in the Django admin, names one person by their login name, their email address or, for somebody whose account is gone, the identifier their records still carry, and gets one answer: every acceptance held for that person, each with the document, the version, the moment it happened, the address it was recorded from where the site keeps one, and the wording stored for that version when it was published. A person the package holds nothing about gets an answer saying so. Every answer states that it covers what this package holds and not what the project holds elsewhere, and reads the same however many times it is produced. The page is the only route that produces it, behind a permission of its own that nobody holds until it is granted, and a refusal says nothing about whether the person has records. The answer is built as sections, so a further kind of record the package comes to hold joins it rather than arriving as a second answer; a project cannot attach its own data to it. A person's own view of what they agreed to is FS-009, and their own copy of their data is FS-012.

## User stories

### US-1 — A member of staff produces everything the package holds about one named person — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a person with acceptances across several documents, **When** a member of staff holding the permission names them on the page, **Then** the answer contains every acceptance held for that person.
2. **Given** that answer, **When** each entry is read, **Then** it names the document by its present name, the version accepted by its number, and the moment the acceptance happened.
3. **Given** several people with acceptances, **When** the answer is produced for one of them, **Then** it contains nothing belonging to anybody else, including another person with the same display name.
4. **Given** a person with several acceptances of one document over time, **When** the answer is produced, **Then** every one of them appears, not only the most recent.
5. **Given** an acceptance recorded with the address the request came from, **When** the answer is produced, **Then** its entry shows that address; an entry whose record holds none shows no address.
6. **Given** a person the package holds nothing about, including somebody who never had an account, **When** the answer is produced, **Then** the page states that nothing is held, as a normal result rather than an error or an empty screen.
7. **Given** a produced answer, **When** it is read, **Then** it names the identifier it was produced for, so the reader can see how the text typed was read.
8. **Given** the same person and no change to the records, **When** the answer is produced twice, **Then** both answers are the same, and nothing in either is a reading of the clock.
9. **Given** a person with acceptances of four documents and a person with acceptances of ten, **When** the answer is produced for each, **Then** it costs the same number of database queries.
10. **Given** the page, **When** it is read, **Then** it has no control to add, change or delete anything.

### US-2 — A member of staff reads, beside each acceptance, the wording the person was shown — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** an acceptance in the answer, **When** its entry is read, **Then** the wording stored for that version at publication is there with it, in full, opened in place under the entry.
2. **Given** an acceptance of a version that has since been superseded, **When** the answer is produced, **Then** it carries the superseded wording, not what is now in force.
3. **Given** a person with acceptances of several versions of one document, **When** the answer is produced, **Then** each entry carries its own version's wording, with no entry borrowing another's.
4. **Given** a renderer setting changed after publication, **When** the answer is produced, **Then** the wording is what was stored at publication: nothing is rendered while the answer is produced.

### US-3 — A member of staff opens, from an acceptance, the version it names in the admin — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a reader who may view versions in the admin, a superuser included, **When** they read the answer, **Then** each acceptance's version number links to that version's change page in the admin.
2. **Given** a reader holding the permission to produce the answer and not the permission to view versions, **When** they read it, **Then** each version number is plain text, with no link that would be refused.
3. **Given** the answer, **When** it is read, **Then** it offers no comparison of versions.

### US-4 — A visitor, signed-in person or member of staff without the permission cannot produce an answer, and learns nothing from being refused — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** somebody not signed in, **When** they request the page, **Then** it is refused and they are sent to the admin's sign-in page.
2. **Given** somebody signed in who is not staff, **When** they request the page, **Then** it is refused.
3. **Given** a member of staff holding every other permission the package defines, the routine `add`, `change`, `delete` and `view` permissions on the page's model included, but not `produce_disclosure`, **When** they request the page, **Then** it is refused with "forbidden".
4. **Given** a refused request naming a person with records and one naming a person without, **When** the two refusals are compared, **Then** they are identical: nothing about the named person is read before the permission is checked.
5. **Given** a member of staff holding the permission, **When** they guess the add, change, delete or history address Django would give the page's model, with an acceptance's key, **Then** each answers "not found": the page is the only address its model serves.

### US-5 — A member of staff produces the answer for a person whose account is gone — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a person whose account was removed while acceptances survive removal, **When** a member of staff names them by the identifier their records carry, **Then** their acceptances are in the answer, each still naming the document, the version and the moment and carrying the wording served.
2. **Given** a person whose account was removed while acceptances are removed with it, **When** the answer is produced for them, **Then** it states that nothing is held.
3. **Given** a mix of people with and without accounts, **When** the answer is produced for one of them, **Then** it contains nothing belonging to anybody else.
4. **Given** text typed into the page, **When** it is read, **Then** an account whose login name matches exactly is taken first, then the one account whose email address matches case-insensitively, and otherwise the text itself as the identifier the records carry.

### US-6 — A member of staff is told what the answer covers, and what it does not — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** any produced answer, **When** it is read, **Then** it states plainly that it covers what this package holds about the person and that the project may hold further records about them elsewhere.
2. **Given** an answer stating that nothing is held, **When** it is read, **Then** it carries the same statement, because "nothing here" is not "nothing anywhere".
3. **Given** a member of staff who published versions, **When** the answer is produced for them, **Then** it lists their acceptances and not the versions they published.
4. **Given** the answer and its documentation, **When** either is read, **Then** neither claims that the answer satisfies a request in full or names a regulation.

### US-7 — A developer grants the permission to the people who field requests — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** the package freshly installed, **When** any account is created, staff or not, **Then** it does not hold `mvp_compliance.produce_disclosure`, and no answer can be produced until somebody grants it.
2. **Given** a member of staff granted `produce_disclosure`, **When** they open the admin index, **Then** it shows **Everything held about a person** under the package's section; **given** staff without it, **Then** the index does not show it.
3. **Given** the package installed, **When** the admin's registrations are read, **Then** the page's model is registered and `Acceptance` itself is not, so no list of every acceptance exists in the admin.

## Behaviour

### Where it is

The page is `admin:mvp_compliance_disclosure_changelist`, at `/admin/mvp_compliance/disclosure/`, shown in the admin index as **Everything held about a person**. It hangs off `Disclosure`, a proxy of `Acceptance` that adds no fields and creates no table, registered with `DisclosureAdmin` so the act has an index entry, an address and a permission of its own. `DisclosureAdmin.get_urls()` returns that one address and never calls Django's, so there is no add, change, delete or history address, and `changelist_view()` builds no change list and no query over acceptances. The page is a `GET` with one field; there is no download and no management command. The package serves its other pages outside the admin (FS-004, FS-008, FS-009, FS-012, FS-013), and none of them produces this answer.

### The permission

`mvp_compliance.produce_disclosure` ("Can produce everything held about a person") is declared on `Disclosure`, whose own content type gives it permissions of its own; nobody holds it until it is granted, as `docs/disclosure.md` shows. Every hook on `DisclosureAdmin` keys on it: `has_view_permission` and `has_module_permission` allow only its holders, and `has_add_permission`, `has_change_permission` and `has_delete_permission` refuse everybody. The routine permissions Django creates for the proxy grant nothing. `admin_site.admin_view` sends a visitor who is not signed in, or is not staff, to the admin's sign-in page; a member of staff without the permission gets "forbidden". The check comes before anything about the named person is read, so a refusal is the same whether or not the person has records.

### Naming a person

`DisclosureForm` has one free-text field, `subject`, labelled "Person". Its text goes to `mvp_compliance.records.resolve_subject()`: an account whose `USERNAME_FIELD` matches exactly; otherwise, where the user model has an `email` field, the one account whose email matches case-insensitively; otherwise the text itself, which is the only way to ask about a removed account, whose acceptances still carry the identifier they were recorded under. Keeping a map from a person to that identifier once their account is gone is the project's responsibility (ADR 0014). Whether records survive removal at all is `MVP_COMPLIANCE_ACCEPTANCES_SURVIVE_ACCOUNT_REMOVAL` (FS-007). The page heads the answer with the identifier it was produced for.

### The answer

`mvp_compliance.records.produce(subject)` reads `Acceptance.objects.for_subject(subject)` with the version and document joined, in one query, in the order the acceptances happened, and returns a `PersonalRecord` whose fields are exactly `subject` and `sections`. A `Section` is a heading, its entries and the template that renders them; today there is one, "Acceptances", rendered by `admin/mvp_compliance/disclosure/acceptances.html`. Each `AcceptanceEntry` carries the document's present name, the version's number, `version_id`, `accepted_at`, `ip_address` and `wording`, which is the version's stored `html`, never rendered again. On the page each acceptance is one line, the document, the version and the moment; the address it was recorded from follows only where the record holds one, and the wording sits folded in a `<details>` element under the line, all of it on the page. The version number links to `admin:mvp_compliance_version_change` for a reader with `perms.mvp_compliance.view_version`, and is plain text otherwise. `PersonalRecord.is_empty` says nothing is held; the page then says so. No clock is read and nothing is stored, so two productions with no change to the records are equal (ADR 0013).

### What it covers, and what it does not

`PersonalRecord.coverage` is shown with every answer, full or empty: it covers what this package holds about this person, and the project may hold further records about them elsewhere that are not included. The answer is about what a person agreed to: it does not list the versions a member of staff published, although each version records its publisher (ADR 0017, FS-001). A further kind of record the package comes to hold joins as another section; there is no registry, hook or setting through which a project or another application adds its own data (ADR 0012). Producing an answer leaves no trace of having been asked. Nothing on the page names a regulation or claims to satisfy a request in full.

## Decisions

Full reasoning, rejected alternatives and history: [decisions.md](decisions.md). Research: [research.md](research.md). The maintainer's notes on the prototype: [planning-notes.md](planning-notes.md).

- **One answer about a person, not a report about acceptances**: a further kind of record joins as a section (ADR 0012).
- **A permission of its own, held by nobody by default**, and refusals that reveal nothing (ADR 0011).
- **The wording travels with the answer, in full**: a reference is not evidence.
- **Producing an answer leaves no trace**, and **the answer carries no time of its own** (ADR 0013).
- **No hooks for the project's own data**; the statement of coverage says what the answer covers.
- **The page is in the admin, on a proxy model with no table**, and it is the only address that model serves (ADR 0011).
- **One route, a `GET`**; no download and no management command.
- **A person is named by free text**, resolved to the identifier the records carry.
- **The optional client address is part of the answer** where a record holds one.
- **No comparison on the page; the version links to the admin** only for a reader who may view versions.
- **The versions a person published are not in the answer** (ADR 0017).

## Out of scope

- The acceptance record, the setting that decides whether records survive an account, and the optional client address: FS-007.
- The publisher kept on a version: FS-001.
- Comparing two versions: FS-005. It is not offered here.
- A signed-in person's own list of what they agreed to: FS-009.
- A person's own copy of their data, and the kinds a project declares for it: FS-012 and FS-011.
- Deleting one's own account, and why acceptances are never erased on request (ADR 0015): FS-013.
- Cookie choices joining the answer: cookie consent, roadmap item R8, no spec yet.
- The site-wide picture of who has accepted what: roadmap item R10, no spec yet.
- Hooks for a project's own data: roadmap item R11, no spec yet.
- A log of who produced whose records: raised, covered by no roadmap item.

## Code

- `mvp_compliance/admin.py` (`DisclosureAdmin`, `has_view_permission`, `has_module_permission`, `has_add_permission`, `has_change_permission`, `has_delete_permission`, `get_urls`, `changelist_view`; URL name `admin:mvp_compliance_disclosure_changelist`)
- `mvp_compliance/records.py` (`produce`, `resolve_subject`, `PersonalRecord`, `PersonalRecord.is_empty`, `PersonalRecord.coverage`, `Section`, `AcceptanceEntry`)
- `mvp_compliance/forms.py` (`DisclosureForm`, field `subject`)
- `mvp_compliance/models.py` (`Disclosure`, permission `produce_disclosure`; `AcceptanceManager.for_subject`, `AcceptanceQuerySet.for_subject`; `Acceptance.Meta.ordering`)
- `mvp_compliance/templates/admin/mvp_compliance/disclosure/produce.html`, `mvp_compliance/templates/admin/mvp_compliance/disclosure/acceptances.html`
- `mvp_compliance/locale/en/LC_MESSAGES/django.po`
- Docs: `docs/disclosure.md`, `docs/models.md` (Keeping surviving records findable), `CONTEXT.md` (**Acceptance**, **Host project**; **Data subject access request** among the terms not used), and `docs/adr/0011-producing-what-is-held-is-an-admin-page-behind-its-own-permission.md`, `0012-the-answer-is-sections-not-a-list-of-acceptances.md`, `0013-an-answer-carries-no-time-of-its-own.md`, `0014-the-project-links-a-surviving-acceptance-to-a-person.md`, `0017-the-answer-about-a-person-covers-their-consent.md`
