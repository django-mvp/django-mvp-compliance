# django-mvp-compliance

Domain model for django-mvp-compliance — legal documents and consent records for
projects built on django-mvp. Cookie consent is planned.

The terms below are the ones to use in issues, commits, tests, model names and templates. Several
exist to keep two things apart that ordinary English runs together: the document a person read, and
the record that they agreed to it. A bug report that confuses those two is unreadable.

## Core concepts

**Document**:
A named legal text that persists across rewordings — a privacy policy, a set of terms, a cookie
policy. It is the thing with a stable identity and a URL. A document holds no text of its own:
every word lives in one of its versions.
_Avoid_: policy (that names one kind of document, not the category), agreement, terms, page.

**Notice**:
A document published to be read and never accepted, such as an impressum. It is versioned and
published like any other document and has a page of its own, but nobody is ever asked to agree to
it: it is never outstanding, and recording an acceptance of one of its versions is refused.
Whether a document is a notice is its kind; the other kind is a document people agree to.
_Avoid_: information page, static page, legal notice (which names a legal category, not the kind).

**Declared document**:
A document the host project names in the setting `MVP_COMPLIANCE_DOCUMENTS`, by slug and name,
so that it exists in every environment before anything is written. Migrating creates a missing
one with no version and leaves an existing one alone. Its kind and enforcement are never
declared.
_Avoid_: registered document, configured document, built-in document.

**Account deletion**:
A signed-in person removing their own account from the account area: every declared kind's
records are deleted by the project's own declaration, then the account itself, in one transaction
that either completes or leaves everything in place. Acceptances are left to the setting that
decides whether they outlive the account. It is the one thing the package deletes that the project
did not name.
_Avoid_: closing, deactivation. Say *deletion* for the account. *Erasure* names one kind's own records
being deleted: see *Erasure*.

**Declared kind**:
A kind of record the host project holds about a person, named by a dotted path in the setting
`MVP_COMPLIANCE_PERSONAL_DATA` and written as a subclass of `PersonalData`. It names a model, its
fields and whose rows belong to a person, and reading it for one user gives a section. The package
holds none of this data and never reads a model the project has not declared. A kind also says how
its records are deleted: `erasure = PersonalData.DELETE`, `erasure = PersonalData.WITH_ACCOUNT`, or
its own `erase(user)`. Deletion is offered only when every declared kind says how.
_Avoid_: data source, collector, exporter, registered model.

**Erasure**:
One declared kind's records being deleted as part of an account deletion, as the kind says in
`erasure = PersonalData.DELETE`, `erasure = PersonalData.WITH_ACCOUNT` or its own `erase(user)`.
It never names deleting an account, and it never names removing a person's acceptances, which a
request cannot do.
_Avoid_: using it for the account, or for anything the package does with acceptances.

**Comparison**:
Two published versions of one document laid side by side as a single text, in which the words the
newer version added are marked as added and the words it removed as removed
(`mvp_compliance.comparison.Comparison`). It is computed from the stored HTML when a page asks for
it and never stored, so it cannot disagree with what a reader was served.
_Avoid_: diff, changelog, revision history.

**Copy**:
The single `.zip` file a signed-in person downloads from the account area's **Your data** page,
after confirming who they are. It holds `index.html` (the same records, readable in any browser),
`data.json` (the records for other software) and the files the declared kinds put into it, and it
always ends with the documents the person agreed to. It is built for the request and kept nowhere.
_Avoid_: export, dump, archive, download (for the file itself), report.

**Slug**:
The document's identifier in its address, such as `privacy-policy`: lowercase letters, digits and
single hyphens. A declared document's slug is fixed from the moment it is declared; any other
slug can change until the document's first version is published and is fixed from then on, so
an address that a page links to never moves. The name stays editable.
_Avoid_: URL, path, key, id.

**Version**:
One revision of a document, holding the Markdown a person wrote and the HTML a reader was served.
A version is what acceptance points at, never the document, because "agreed to the privacy policy"
without a version is not evidence of anything. A version gets its number when it is published: the
year and its place among the document's versions published that year, such as 2026.2. A draft has
none.
_Avoid_: revision, edition, draft (that is a state a version can be in, not a synonym for it).

**Published**:
The state of a version that is live and immutable. Publishing is one-way: a published version is
never edited again, and a correction of any size means a new version. This is the constraint the
package exists to provide, and it outranks convenience everywhere it conflicts with it.
_Avoid_: active, live, released, final.

**Publisher**:
The account that put a version in force, kept on the version when it is published and never
changed after. It is recorded as the account and as that account's identifier, so a version can
still say "Account removed" once the account is gone, without naming anyone. A version
published from code with nobody named has no publisher, and says so.
_Avoid_: author (the person who wrote the wording may be someone else), approver, owner.

**Summary**:
What changed in a version since the version before, in a sentence or two of plain text, written
by whoever prepares the version. It is optional and part of the version: written while it is a
draft and never changed once it is published. A person asked to agree to a document they agreed
to before is shown the summary of every version published since the one they last accepted.
_Avoid_: changelog, release notes, change note, diff.

**Draft**:
A version that has never been published. It can be edited and previewed freely, and it is invisible
to everyone but the people who manage documents. A draft has no legal meaning at all.

**Current**:
The one published version of a document that a reader is served today and that acceptance is
measured against. Exactly one per document.
_Avoid_: latest (a draft can be more recent), active.

**Pending**:
A draft locked for translation. Its document, wording and summary no longer change, so translators
work against text that will not move. It is a draft in every other respect: no number, no standing,
invisible to readers, and it can be discarded. It becomes published like any draft, or returns to a
draft so its wording can change again.
_Avoid_: frozen, awaiting, locked (that is what is done to it), outstanding (a different term below).

**Translation**:
The wording of one pending or published version in one language other than the main language. The
version's own wording governs and is taken to be in the main language; a translation is never what
an acceptance points at. Once a wording has been live it is kept as it was, and a correction is a
new wording that replaces it.
_Avoid_: reading, locale, copy, version (a translation is not a version).

**Live**:
A translation's current wording once its version is published. A wording put live on a pending
version is current but not yet live; it is served from the moment the version is published. It is
not a synonym for published, which is a state of a version.
_Avoid_: active, released, in force (that is a version's).

**Superseded**:
A published version that is no longer current. It stays readable at its own URL forever, because
someone accepted it and is entitled to see what they accepted.
_Avoid_: archived, expired, retired, old.

**Acceptance**:
The record that one user agreed to one version of one document, at a time. Immutable, like the
version it points at. An acceptance is a historical fact rather than a status: it is never edited
or withdrawn, and a user who accepts a newer version gains a second acceptance rather than
replacing the first.
_Avoid_: agreement, consent (that is the wider term below), sign-off, approval.

**Outstanding**:
A document people agree to, with a version in force, whose current version a given user has not
accepted. It is a fact about one document and one user, read from the acceptances whenever it is
asked and never stored. A notice is never outstanding. The page that asks calls an outstanding
document "required" when the person cannot go on without accepting it and "optional" when they
can; which is which is decided by *Enforcement*, not by being outstanding.
_Avoid_: pending, unaccepted, unsigned, due.

**Consent**:
The umbrella for everything this package records about what a person allowed — acceptances and
cookie choices together. Use it when both are meant, and the narrower word when only one is.

**Cookie choice**:
What a visitor decided about one cookie category. Distinct from an acceptance in two ways that
matter: it belongs to a visitor rather than a user, and it can be changed, because a person may
withdraw consent for cookies at any time.
_Avoid_: cookie consent (ambiguous between the choice and the mechanism), preference, opt-in.

**Cookie category**:
A group of cookies a visitor accepts or declines as one, because nobody makes that decision per
cookie. Analytics is a category.
_Avoid_: group, type, purpose, bucket.

**Visitor**:
Whoever is reading the site, signed in or not. Cookie choices belong to a visitor. Acceptances
cannot, because an acceptance names a person.
_Avoid_: anonymous user (a visitor may well be signed in), guest, session.

**User**:
A signed-in account, Django's `AUTH_USER_MODEL`. Acceptances belong to users and to nothing else.

**Compliance editor**:
Whoever is responsible for the wording of a site's legal documents — not assumed to be a
developer, an employee, or familiar with Markdown. Writes and publishes versions through the
admin's formatting-control editor.
_Avoid_: author (too generic — this package's other roles write things too), admin (names the
Django feature, not the person), legal team (an editor may be neither legal nor a team).

**Enforcement**:
Stopping a signed-in user who has not accepted the current version of a document from continuing,
and sending them somewhere they can read it and accept. Set on each document, which is enforced
when it is created unless its editor chooses otherwise, and off is a legitimate answer: a cookie
policy is usually published without being enforced. It takes effect only on a site that has
switched the check on.
_Avoid_: gating, blocking, guarding, interception.

**Host project**:
The Django project that installs this package. It owns the theme, the base template, its own user
model, and every piece of personal data this package does not hold.
_Avoid_: consumer, client, downstream, user (which means something specific here).

## Terms deliberately not used

**Compliant / compliance** (as a property of a site): the package name says what area it covers.
It never describes an outcome it cannot deliver. A feature makes something *recorded*,
*published* or *enforced* — never *compliant*.

**GDPR** (as a feature name): a regulation is not a feature, and naming one in code implies the
code satisfies it. Name the mechanism instead.

**Data subject access request / DSAR** (as something this package performs): it gives a person a
copy of what this package holds and of the kinds the project declares, and deletes an account with
the kinds the project declares. It never finds or deletes data nobody declared, and no name here
may suggest it does.

**Policy**: ambiguous between a legal document and a rule the code enforces. Say *document*, or
name the specific one.

**Banner**: names one possible presentation of the cookie consent flow. Say *cookie consent*, and
let the template decide what it looks like.
