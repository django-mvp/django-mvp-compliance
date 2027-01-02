# Data model

The foundation everything else in this package sits on: a document with a lasting
identity, and the sequence of versions underneath it.

## `Document`

A named legal text — a privacy policy, a set of terms, a cookie policy. It has a
lasting identity, a unique `name` and a unique `slug`, and it holds no wording of its
own: every word lives in one of its versions.

```python
from mvp_compliance.models import Document

privacy = Document.objects.create(name="Privacy policy", slug="privacy-policy")
```

The `slug` is the document's identifier in its address: the page that shows the version
in force is served at `<prefix>/privacy-policy/`. See [pages.md](pages.md), and [The slug](#the-slug)
for what it may be.

### The kind

A document is one of two kinds, held on `kind` and named by `Document.Kind`:

- `Document.Kind.AGREED`, "Agreed to", is the default: a document people agree to, such as a
  privacy policy or terms of use.
- `Document.Kind.NOTICE`, "Notice", is a document published to be read and never accepted,
  such as an impressum.

```python
impressum = Document.objects.create(
    name="Impressum", slug="impressum", kind=Document.Kind.NOTICE
)
```

A document created without a kind is one people agree to. The kind says nothing about the
document's versions: a notice is versioned, published, numbered and read at its own page exactly
like any other document. What differs is that nobody is ever asked to accept it. See [Outstanding](#outstanding) and
[Acceptance](#acceptance).

The kind can be changed at any time, in either direction, and nothing else changes with it. Set it
and save, or update it in bulk:

```python
impressum.kind = Document.Kind.AGREED
impressum.save()

Document.objects.filter(slug="impressum").update(kind=Document.Kind.NOTICE)
```

No version and no acceptance is written, edited or removed by either, so a document with published
versions and recorded acceptances keeps every one of them. What changes is the answer to what is
outstanding, at once. A document made a notice is outstanding for nobody, and its recorded
acceptances still appear in [what is held about a person](#producing-what-is-held). A notice made
a document people agree to is outstanding for everyone who has not accepted the version now in
force, and an acceptance recorded before it became a notice counts again. No permission beyond
changing the document is needed. See [Writing and publishing a
document](authoring.md#documents-people-agree-to-and-notices) for how an editor does it.

### Enforcement

`enforced` says whether a document is one a person can be stopped over until they accept it. A
document created without a choice is enforced, so a site that wants a cookie policy published but
never required switches it off.

```python
cookies = Document.objects.create(
    name="Cookie policy", slug="cookie-policy", enforced=False
)
```

Like the kind, it is not frozen by publication. Set it and save, or update it in bulk, in either
direction and at any time:

```python
cookies.enforced = True
cookies.save()

Document.objects.filter(slug="cookie-policy").update(enforced=False)
```

No version and no acceptance is written, edited or removed by either, so a document with published
versions and recorded acceptances keeps every one of them. The field is read by
[`enforced_outstanding_for()`](#enforced-and-outstanding) and by the page that asks, which marks a
document required or optional from it. `outstanding_for()` ignores it. A notice
is never outstanding, so it is never stopped over whatever its `enforced` says.

### The permission to continue without accepting

`Document` carries one permission, `skip_agreement`, with the name "Can continue without accepting
enforced documents". Its content type is `Document`, so it is asked for as
`mvp_compliance.skip_agreement` and granted in the admin like any other, to a user or to a group:

```python
user.has_perm("mvp_compliance.skip_agreement")
```

On a site that has switched the [check](enforcement.md) on, an account that holds it, directly or
through a group, is never stopped. A superuser holds every permission, so a superuser is never
stopped either. Holding it records nothing and changes nothing about what is
[outstanding](#enforced-and-outstanding) for the account. See [Letting accounts
past](enforcement.md#letting-accounts-past). The permission is declared by the migration that adds
`enforced`, `0002`, and Django creates it when `migrate` next runs.

### Declaring documents

A site that links to a document in its footer or its templates can declare it in the settings,
by slug and name, and have it exist in every environment:

```python
# settings.py
MVP_COMPLIANCE_DOCUMENTS = {
    "privacy-policy": "Privacy policy",
    "terms-of-use": "Terms of use",
    "impressum": "Impressum",
}
```

The setting is empty when unset. `migrate` creates each declared document that does not exist
yet, with its slug and name and no version. The model's defaults fill in the rest: the kind is
*agreed to* and the document is enforced, so declare nothing about either, and change them in
the admin. A declared document with no version has no page, is absent from
`Document.objects.in_force()` and is outstanding for nobody. Its address is
`{% url 'mvp_compliance:document' 'privacy-policy' %}` from the day it is declared, and shows
the version in force once one is published.

Only a missing document is created. One that already has the declared slug is left exactly as
it is, including its name, its kind and its versions, and so is a document whose declaration is
later removed. Declaring never updates or deletes anything.

A declaration is refused when its slug or name breaks a rule a document's fields hold (a capital
in the slug, a reserved slug, an empty name), when its name starts or ends with a space, when its name already
belongs to a document under another slug, or when two declarations give the same name. `migrate`
then raises `ImproperlyConfigured`, names every faulty declaration by its slug and, for a name
that clashes, the slug of the other document, and creates none of the declared documents in that
run. The migrations themselves have already been applied. Fix the setting and run `migrate`
again: it completes what was skipped. `migrate` shows the message in English whatever the
language of the site.

`mvp_compliance.conf.declared_documents()` returns the setting as the project wrote it, an empty
dict when it is unset (a value that is not a mapping is reported by `mvp_compliance.E010`), read
each time it is called. `mvp_compliance.declared.create_declared_documents` is
the `post_migrate` receiver that creates the missing documents, and
`mvp_compliance.declared.declaration_faults(missing, owners)` is the check it runs first. It
takes the declarations no document has, as slug to name, and the slug of the document that
already holds each name, and returns one message per faulty declaration. It returns an empty
list when all are sound.

#### Declared documents in tests and seed data

Test databases are migrated too, so every declared document already exists in each one, with no
version. Declaring a document and creating it are two ways to get the same row, not steps to
combine. A test, factory, fixture or seed command that creates a document with a declared slug or
name fails with `IntegrityError`, and a count of all documents includes the declared ones. Fetch
the declared document instead:

```python
privacy = Document.objects.get(slug="privacy-policy")
```

A test that needs a database with no documents in it overrides the setting with
`MVP_COMPLIANCE_DOCUMENTS = {}` for its test settings, or creates its documents under slugs and
names the project does not declare.

### The slug

A slug is lowercase letters and digits joined by single hyphens, so `privacy-policy` is
valid and `Privacy_Policy`, `-privacy` and `privacy-` are not. `full_clean()`, which the
admin calls, refuses the others. The rule is `mvp_compliance.models.lowercase_slug`, a
`RegexValidator` you can reuse on your own forms. Writing through the ORM is not validated, the same as every
other field, and a slug no address matches answers "not found".

The slugs `agreed`, `agree`, `data`, `delete` and `deleted` are reserved: they are the addresses
of the list of what a person agreed to, of the page that asks, of the page a person downloads their
data from, of the page where a person deletes their account, and of the page they see afterwards,
and no document is served at any of them.
`Document.RESERVED_SLUGS` holds the reserved slugs, and the validator
`mvp_compliance.models.unreserved_slug` refuses them with the code `reserved`. It runs where
`lowercase_slug` does, in forms and `full_clean()`, so the admin's add form refuses both.
`Document.objects.create(slug="agree")` is not stopped, but the address still answers with the
page, never with that document. A document that was published under `agree` before the slug was
reserved keeps its versions and its acceptances, and its own page is no longer reachable. Its slug
is fixed once a version is published, as the section on [when the slug is
fixed](#when-the-slug-is-fixed) says, so the package cannot give it another.

### When the slug is fixed

A slug is fixed from the start when the project declares it in `MVP_COMPLIANCE_DOCUMENTS`
(see [Declaring documents](#declaring-documents)), and otherwise from the moment the document's
first version is published. Either way an address that a page links to must keep working. The
name, the kind and the enforcement stay editable, and the pages keep their addresses and show
the new name.

A declared document is fixed while its slug is in the setting, with or without a version.
`document.save()` with a different slug, `Document.objects.filter(...).update(slug=...)` and
`Document.objects.bulk_update(documents, ["slug"])` raise `DeclaredDocumentError` and leave
the stored slug as it was. The admin shows the slug read-only. The check reads the slug
stored in the database, so a save that renames a document away from a declared slug is
refused too. Remove the declaration from the setting and the document follows the rule for
an undeclared one again:

```python
from mvp_compliance.exceptions import DeclaredDocumentError

privacy.slug = "privacy"
try:
    privacy.save()
except DeclaredDocumentError:
    ...  # "privacy-policy" is declared; its slug stays as it was
```

An undeclared document is fixed when any of its versions is current or superseded. After
that, the same three routes raise `PublishedVersionError` and leave the stored slug as it
was:

```python
from mvp_compliance.exceptions import PublishedVersionError

privacy.slug = "privacy"
try:
    privacy.save()
except PublishedVersionError:
    ...  # the document has a published version; its slug stays "privacy-policy"
```

Saving a document with the slug it already has is always allowed, and so is a save whose
`update_fields` leaves `slug` out. `update()` and `bulk_update()` are stricter: on a declared
document or one with a published version they refuse any slug value, including the one it
already has. The messages are also available as `Document.DECLARED_SLUG_MESSAGE` and
`Document.SLUG_FIXED_MESSAGE`. When both rules hold, `DeclaredDocumentError` is the one raised.

`update()` also holds a new slug to the rules for what a slug may be: a value
with capitals, an underscore or a doubled hyphen, or one the package's own pages answer to, raises
`ValidationError` and writes nothing, as the admin's form would refuse it.

`save()`, `update()`, `bulk_update()` and the admin refuse. Three routes are not guarded:
`bulk_create()` with `update_conflicts=True`, `Document._base_manager`, and the historical
model inside a data migration. They write the slug without asking either rule.

### Documents with a version in force

`Document.objects.readable()` narrows to the documents that have a current version and loads
nothing more, for a list of names and links. `Document.objects.in_force()` returns the same
documents, and
leaves out one that has only drafts and one that has no versions at all. Each document
comes back with its current version already fetched, as a list of one on
`current_versions`, so reading it costs no query per document:

```python
for document in Document.objects.in_force():
    version = document.current_versions[0]
    print(document.name, version.number)
```

## `Version`

One revision of a document, holding the Markdown its author wrote.

```python
from mvp_compliance.models import Version

Version.objects.create(document=privacy, markdown="# Privacy policy\n\n...")
```

A version belongs to exactly one document, through `Version.document`, and a
document's versions come back through `document.versions.all()` in the order they
were published, drafts last. `Version.number` is assigned when the version is
published: the year of publication, in the site's own time zone (`TIME_ZONE`, whichever zone is
active for the person publishing), and its place among
the document's versions published that year, so `"2026.1"`, `"2026.2"`, then
`"2027.1"`. It is never supplied by whoever writes the version. A draft's number is
`None`, so drafts that are never published leave no gaps, and the database refuses
a second version with a number its document already has.

`Version.summary` is an optional plain-text note of what changed since the version
before, written by whoever prepares the version. It is empty unless somebody writes
one, and the page that asks a person to agree shows it to a person who agreed to an
earlier version (see [pages.md](pages.md#asking-a-person-to-agree)):

```python
Version.objects.create(
    document=privacy,
    markdown="# Privacy policy\n\n...",
    summary="We now say how long we keep your address.",
)
```

### Publishing

A version starts as a **draft**: no legal standing, invisible to readers, freely
editable and freely discardable.

```python
version = Version.objects.create(document=privacy, markdown="# Privacy policy\n\n...")
version.status  # Version.Status.DRAFT
version.is_published  # False
```

Calling `version.publish()` renders `version.markdown` to HTML, then makes the
version **current** for its document — the one in force — and moves whichever
version was current before it to **superseded**. A document has at most one
current version at any moment, held by a database constraint rather than by the
method:

```python
version.publish()
version.status  # Version.Status.CURRENT
version.published_at  # the moment it was published
version.html  # the HTML a reader is served, rendered from version.markdown
```

`publish()` takes the account doing it, `publish(publisher=user)`, and records it on the version
along with that account's primary key as text, written by the same
`Acceptance.subject_of()` an acceptance uses. Called without one, it records nobody:

```python
version.publish(publisher=request.user)
version.publisher  # the user
version.publisher_subject  # str(user.pk)
```

A draft has neither. `version.publisher_display` says what to show a person, and never
a removed account's identifier:

| The version | `publisher_display` |
|---|---|
| is a draft | `None` |
| was published by an account that still exists | `str(version.publisher)` |
| was published by an account since removed | "Account removed" |
| was published with nobody named, or before publishers were recorded | "Unknown publisher" |

Removing the publisher's account succeeds and leaves the version otherwise unchanged:
`publisher` becomes empty and `publisher_subject` stays.

Once the publication commits, `publish()` sends the `version_published` signal; see
[announcing.md](announcing.md).

Publishing a version that is neither a draft nor pending raises
`mvp_compliance.exceptions.PublishError` and changes nothing about the document. The same
applies when something else published the version first and this copy of it is out of date,
so a caller that catches `PublishError` catches both. Publishing is also refused, before anything is written,
when the rendered output is empty once whitespace is stripped — a draft whose markdown
produces nothing has nothing to publish. Publishing is one-way: the
package offers no `unpublish`, `revert`, `rollback`, `restore` or `make_current` — a
correction of any size is published again as a new version.

Two people publishing one document at the same moment: on PostgreSQL and MySQL the second waits for
the first, then finds the version it meant to publish already replaced. SQLite takes no row locks,
so the second write fails with `database is locked` or because the number is already taken. Both
come back as a `PublishError` saying somebody else published at the same moment, which the admin
shows as a message, never a server error. `mvp_compliance.models.is_simultaneous_write()` is what
tells those two failures from any other.

### The pending state

A version is in one of four states, the values of `Version.Status`:

| `version.status` | Meaning |
|---|---|
| `DRAFT` | Never published and not locked. Freely editable and discardable. |
| `PENDING` | A draft locked for translation: its `document`, `markdown` and `summary` no longer change. |
| `CURRENT` | The version in force. |
| `SUPERSEDED` | Published, and replaced by a later one. |

A pending version is still a draft in every other respect. It has no number, no standing and no
rendered output, readers are never served it, and it can be discarded. Locking exists so the
people translating it work against wording that will not move.

```python
version = Version.objects.create(document=privacy, markdown="# Privacy policy\n\n...")
version.lock_for_translation()
version.status  # Version.Status.PENDING
version.is_published  # False
```

`lock_for_translation(by=None)` raises `PublishError`, and writes nothing, when the version is not
a draft, when its Markdown renders to nothing, or when it says exactly what the version in force
already says. Locking does not render or store anything. `by` names the account locking it and is
not recorded on the version.

`return_to_draft(by=None)` is the way back. It raises `PublishError` unless the version is pending.
Every translation of it that was put live goes back to a draft in the same transaction, with its
wording kept, because the version's wording is about to change and the translations have to be
read against the corrected text before any goes live again.

```python
version.return_to_draft()
version.status  # Version.Status.DRAFT
```

`publish()` accepts a pending version as well as a draft. Both unpublished states are listed in
`Version.UNPUBLISHED`.

A pending version is not published, so `version.is_published` is `False` for it, and
`Version.objects.published()` leaves it out; it lists current and superseded versions only.
`Version.objects.pending()` is the queryset of pending versions, and `Version.objects.drafts()`
lists only versions that are plain drafts. The same methods are on `document.versions`.

Saving a pending version with a different `document`, `markdown` or `summary` raises
`PublishedVersionError`, as do an `update()` or `bulk_update()` that would change one of them.
Discarding one is allowed, and takes its translations with it.

### Rendering

`version.html` is produced once, at publication, by
`mvp_compliance.rendering.MarkdownRenderer` — never again on the way a stored
version is read, so a later change to the renderer cannot alter what a published
version already says:

```python
from mvp_compliance.rendering import MarkdownRenderer

MarkdownRenderer().render("# Heading\n\nSome *text* and a [link](https://example.com).")
```

The output is sanitised against an explicit allow list. Headings, paragraphs,
lists, emphasis, links, blockquotes, code and tables survive. `<script>`,
`<style>`, `<iframe>` and any `javascript:` URL do not.

The renderer also discards characters that change what text says without being
visible in it: the Unicode direction overrides, which reorder the characters
after them, and the zero-width characters, which let two words read as one.
Neither is reachable through the tag and attribute allow list, because neither
is a tag or an attribute, and what is rendered is stored permanently.

A host project that wants a different allow list subclasses `MarkdownRenderer`
and points the `MVP_COMPLIANCE_RENDERER` setting at it as a dotted path:

```python
# settings.py
MVP_COMPLIANCE_RENDERER = "myproject.rendering.MyRenderer"
```

`mvp_compliance.rendering.get_renderer()` resolves that setting, defaulting to
`MarkdownRenderer` when it is unset, and `mvp_compliance.rendering.render_markdown(source)` renders
with the class it names. The package renders through that one call everywhere.

### Immutability

Once a version is published — current or superseded, `version.is_published` — its
`document`, `number`, `markdown`, `summary`, `html`, `published_at`, `publisher` and
`publisher_subject` can never change again. The one exception is removing the publisher's account, which clears
`publisher` and keeps `publisher_subject`.
Only `status` can, because moving from current to superseded is the one change a
published version ever undergoes:

```python
version.markdown = "Revised wording"
version.save()  # raises PublishedVersionError; the stored wording is untouched

Version.objects.filter(pk=version.pk).update(markdown="Revised wording")  # same
Version.objects.bulk_update([version], ["markdown"])  # same
Version.objects.bulk_create(  # same: an upsert onto the stored row
    [rewritten], update_conflicts=True, unique_fields=["id"], update_fields=["markdown"]
)
version.delete()  # raises PublishedVersionError; a published version can't be deleted
Version.objects.filter(pk=version.pk).delete()  # same
```

`delete()` asks the stored row, under a lock, not the instance. An instance read while the version
was a draft, or built as `Version(pk=...)`, cannot delete it once it has been published.

A version's `status` is guarded too, because which version was in force on a given day is part of
the evidence. `update()` refuses it outright: publishing the next version supersedes the one in
force through the plain base manager, the one route that may. Through `save()` it moves only
the three ways the model's own methods move it: draft to pending (locking), pending to draft (returning), and draft or pending to
current (publishing). Anything else, such as making an earlier version current again or
superseding the version in force with nothing to replace it, raises `PublishedVersionError`.

A draft is unaffected by any of this: it stays freely editable and freely
discardable until the moment it is published. A correction, of any size, is always
a new version — never an edit to the one that carries the error, which stays
readable at its own standing.

The guard on the four write routes above lives on `Version`'s default manager,
`VersionManager`, and the queryset behind it, `VersionQuerySet` — both importable
from `mvp_compliance.models`, and both plain subclasses with no configuration of
their own. `VersionManager.use_in_migrations` is set, so a historical `Version`
model inside a migration inherits the same guard.

Deleting a `Document` that still holds any version — draft, current or superseded —
raises `django.db.models.ProtectedError` and leaves the document in place; a
document holding none deletes normally. This is `Version.document`'s
`on_delete=PROTECT`, enforced by Django's deletion collector on every route,
including a queryset delete and a cascade from elsewhere — the package adds no
override on either side.

`mvp_compliance.exceptions.PublishedVersionError` is what every route above raises.

### Retrieval

The version in force — `document.current` — is a property returning the current
`Version`, or `None` when nothing has ever been published. `None` is a normal
answer, not an error:

```python
document.current  # the Version in force, or None
```

One version by its number, the plain Django idiom, no wrapper method:

```python
document.versions.get(number="2026.2")
```

The published history, in order, with drafts and pending versions absent — `VersionQuerySet.published()`,
reachable through the related manager on any document:

```python
document.versions.published()  # every version that has ever been current, in order
```

`VersionQuerySet.with_replaced_at()` annotates each version with `replaced_at`, the
moment the next published version of the same document took over, and `None` for the
version in force. Drafts never count as a replacement. It costs no extra query however
many versions are read:

```python
for version in document.versions.published().with_replaced_at():
    print(version.number, version.published_at, version.replaced_at)
```

`VersionQuerySet.since_last_accepted_by(user)` narrows to the versions published
after the latest version of the same document `user` accepted. A document `user`
has never accepted contributes nothing. It is one query however many documents are
read:

```python
changed = Version.objects.published().since_last_accepted_by(user)
changed.exclude(summary="").order_by("-published_at")  # what to tell them, newest first
```

`VersionQuerySet` also carries `.drafts()`, the versions that are neither published nor
locked for translation, `.pending()`, the ones that are locked, and `.current()`, the
queryset `document.current` is built on top of. All of them are available both as
`Version.objects.<method>()` and as `document.versions.<method>()`.

`VersionQuerySet.missing_translation(language=None)` narrows to the pending and published
versions with no current translation in `language`. Given no language it asks about every
language the site offers, and lists a version that lacks any of them. Drafts are never listed,
because they cannot be translated. A current translation of a pending version counts as present,
whether or not the version is published yet. It is one query however many versions are read:

```python
Version.objects.missing_translation("de")  # the versions with no German wording
Version.objects.missing_translation()      # missing any offered language
```

It returns nothing when `language` is not given and the site offers none. The admin's
**Missing a translation** filter on the versions list is this method.

## `Translation`

A wording of one pending or published version in one language other than the site's main
language. The version's own `markdown` is the wording of the version, written in the main
language, and it is the only text that governs: an acceptance points at the version, and a
translation is never what a person accepted.

```python
from mvp_compliance.models import Translation, Version

version = Version.objects.create(document=privacy, markdown="# Privacy policy, second edition\n\n...")
version.lock_for_translation()

translation = Translation.objects.create(
    version=version,
    language="de",
    markdown="# Datenschutzerklärung\n\n...",
)
translation.status  # Translation.Status.DRAFT
translation.publish()
translation.status  # Translation.Status.CURRENT
```

The fields are `version` (reached back as `version.translations`), `language`, `markdown`, an
optional plain-text `summary`, `html`, `status`, `published_at`, `publisher` and
`publisher_subject`. They behave as the same-named fields of `Version` do. `html` is rendered once,
when the wording is put live, and is empty for a draft. `status` is `DRAFT`, `CURRENT` or
`SUPERSEDED`. `published_at` is when it was put live, and the publisher is recorded the same way
as a version's, including the `publisher_display` property and its three answers. A database
constraint holds at most one current wording per version and language.

Creating a translation raises `mvp_compliance.exceptions.TranslationError`, and writes nothing,
when the version is a draft, when `language` is the main language, or when the site does not
offer `language`.

### Which languages are offered

The site's `LANGUAGES` setting decides. A version can be translated into each language in it
except the main language, `LANGUAGE_CODE`. Django's own default `LANGUAGES` lists every language
it ships, so until a site sets its own, none is offered.

```python
# settings.py
LANGUAGE_CODE = "en"
LANGUAGES = [("en", "English"), ("de", "German")]
```

```python
from mvp_compliance.models import SiteLanguages

SiteLanguages.main()        # "en"
SiteLanguages.offered()     # [("de", "German")]
SiteLanguages.name("de")    # "German"
```

`SiteLanguages.main()` resolves `LANGUAGE_CODE` against `LANGUAGES`, so `en-us` stands for `en`.
`SiteLanguages.offered()` returns a `(code, name)` pair for each language the site offers, read
when called, so a change to the setting takes effect on the next request. `SiteLanguages.name(code)`
is the label the site gave the language, else Django's name for it, else the code. A translation says the
same through `translation.language_name`, and `translation.is_offered` says whether its language is
still offered. A translation in a language the site stops offering is kept, shown as such in the
admin, and cannot be put live.

### Putting a translation live

`translation.publish(publisher=None)` puts a draft wording live, and supersedes whichever wording
was current for the version and language. The version and its acceptances are not touched. It
raises `PublishError`, and writes nothing, when the wording is not a draft, when its language is
no longer offered, when its version is a draft, when it has a summary and the version has none to
translate, when it renders to nothing, or when it says exactly what the current wording says.

A translation put live on a pending version is current, but no reader is served it until the
version is published. `Translation.objects.live()` is the queryset of wordings a reader is
served: the current wording of each published version. `translation.live_since` says when a
reader could first have been served the wording, which is the later of when it was put live and
when its version was published, and is `None` for a draft, for a wording on a version not yet
published, and for one replaced before its version was published. In this package, **live** has
exactly that meaning, which is narrower than published.

`Translation.objects.with_replaced_at()` annotates `replaced_at` with the moment the next wording
for the same version and language was put live, and `None` for the current wording and for drafts.
It costs no extra query however many rows are read.

### Immutability

Once a wording has been put live, whether or not its version is published yet, its `version`,
`language`, `markdown`, `summary`, `html`, `published_at`, `publisher` and `publisher_subject` can
never change, and it cannot be deleted. Only `status` moves, from current to superseded. Only a
draft translation stays editable. The one exception is returning a pending version to draft, which
returns its translations to draft with it, so they can be read again against the corrected
version. Discarding a pending version removes its translations with it. That is the one route
that deletes a wording that has been live, and it works because Django's cascade deletes through its
own collector and never calls `TranslationQuerySet.delete()` (ADR 0032).

A draft translation is put live with the wording the database holds. A `markdown` or `summary`
changed on the instance and not saved makes `publish()` raise `PublishError`, as `Version.publish()`
does, so the stored Markdown and the frozen HTML cannot disagree.

```python
translation.markdown = "Revised wording"
translation.save()  # raises PublishedTranslationError once it has been put live
Translation.objects.filter(pk=translation.pk).update(markdown="x")  # same
translation.delete()  # same
```

A correction is a new wording that replaces it, never an edit: the earlier wording stays on record
as superseded, readable in full. `TranslationQuerySet.frozen()`, as in `Translation.objects.all().frozen()`, narrows to the
wordings that can no longer change. `TranslationManager` and `TranslationQuerySet`, importable from
`mvp_compliance.models`, carry the guard on the write routes above. `VersionQuerySet` and
`TranslationQuerySet` share one implementation of it, `HeldRowsQuerySet`, which says which rows
are held and which fields freeze and refuses `update()`, `delete()` and an upsert through
`bulk_create()` once; `FrozenRow` is the base `Version` and `Translation` share for the frozen
field helpers, `stored_row()` and `publisher_display`. A project that writes its own model of
the same shape can use them, and they carry no configuration, and
`TranslationManager.use_in_migrations` is set so a historical model inside a migration inherits
it. `mvp_compliance.exceptions.PublishedTranslationError` is what each route raises.

### Account removal

Removing the account that put a wording live succeeds and leaves the translation otherwise
unchanged: `publisher` becomes empty, `publisher_subject` stays, and `publisher_display` reads
"Account removed".

### Exceptions

All are in `mvp_compliance.exceptions`, and a refused call writes nothing.

| Exception | Raised when |
|---|---|
| `TranslationError` | A translation is created for a version that is still a draft, in the site's main language, or in a language the site does not offer |
| `PublishedTranslationError` | A wording that has been live is changed or deleted, by `save()`, `update()`, an upsert through `bulk_create()`, or `delete()` |
| `PublishError` | A translation is put live when it is not a draft, its language is no longer offered, its version is a draft, it renders to nothing, or it says what the current wording says. Also what locking and returning a version raise |

### Comparing wordings

`mvp_compliance.models.same_wording(one, other)` says whether two Markdown wordings say the same
thing for the purpose of refusing a duplicate. It ignores line endings and surrounding whitespace.
It is what `Version.publish()` and `Translation.publish()` use, and it is a function of the module
rather than a method of `Version`.

## `Acceptance`

The record that one person accepted one published version, at one moment. It names
the user, the version and when it happened, and points at a version — never at a
document, because a document has said different things at different times and a
record naming only the document couldn't say which of them the person saw.

```python
from mvp_compliance.models import Acceptance

acceptance = Acceptance.objects.record(user, privacy.current)
acceptance.user        # the user
acceptance.version     # the exact Version they accepted
acceptance.accepted_at # the moment it happened
```

`Acceptance.objects.record(user, version)` writes one. [`record_many()`](#recording-several-at-once)
writes several in one go. Recording against a version that has never been published —
`version.is_published` is `False` — is refused:

```python
Acceptance.objects.record(user, draft_version)  # raises RecordError; writes nothing
```

A superseded version is accepted; only a draft is refused, because a draft has no
standing for anybody to agree to. There is no way to record an acceptance of a
`Document` — `Acceptance` has no field and no manager method that takes one.

A version of a [notice](#the-kind) is refused too, the version in force and a superseded
one alike, every time it is asked:

```python
Acceptance.objects.record(user, impressum.current)  # raises RecordError; writes nothing
```

The refusal reads the document's kind from the database when the acceptance is made, so it
holds for a document that became a notice after a person accepted it: `record()` raises
rather than handing back the record that is already there, and that record is left exactly
as it was. These routes refuse, each with `RecordError`, an acceptance of a notice, of a draft or of a
pending version, and a `subject` that is not the primary key of the `user`. A new row with no
`subject` takes its user's, so nothing is filed under nobody:

- `Acceptance.objects.record()` and `Acceptance.objects.record_many()`,
- `Acceptance.objects.create()` and saving a new `Acceptance(...)`, which is what
  `get_or_create()` does when it creates,
- `Acceptance.objects.bulk_create()`, which refuses the whole batch when any version in it
  belongs to a notice, and writes none of it,
- the async forms of those: `acreate()`, `aget_or_create()` and `abulk_create()`.

`Acceptance._base_manager.bulk_create()` is a plain manager and is not one of them. The rules
live with the data, so a fixture or a data migration that goes through the default manager meets
them too. Nothing in
this package calls it, and it is not a route to rely on.

Accepting a later version of the same document is a second record, not a change to
the first: the earlier acceptance is left exactly as it was, and both stand.

```python
version_one = Version.objects.create(document=privacy, markdown="# Privacy policy\n\n...")
version_one.publish()
first = Acceptance.objects.record(user, version_one)

version_two = Version.objects.create(document=privacy, markdown="# Privacy policy\n\n...v2")
version_two.publish()  # supersedes version_one
second = Acceptance.objects.record(user, version_two)

first.version  # still version_one — unchanged
Acceptance.objects.filter(subject=Acceptance.subject_of(user)).count()  # 2
```

Recording the same person's acceptance of the same version again — including two
attempts at once — succeeds and returns the record that already exists. It does not
raise and it does not write a second row:

```python
again = Acceptance.objects.record(user, version_two)
again == second  # True — the record that already existed, not a new one
Acceptance.objects.filter(version=version_two).count()  # still 1
```

A person's acceptances always come back in the order they happened, oldest first.

### Immutability

Once written, an acceptance is finished. Every route the package offers to change
or delete one is refused:

```python
acceptance.subject = "tampered"
acceptance.save()  # raises RecordedAcceptanceError; the stored row is untouched

Acceptance.objects.filter(pk=acceptance.pk).update(subject="tampered")  # same
Acceptance.objects.bulk_update([acceptance], ["subject"])  # same
acceptance.delete()  # raises RecordedAcceptanceError; an acceptance can't be deleted
Acceptance.objects.filter(pk=acceptance.pk).delete()  # same
```

The guard lives on `Acceptance`'s default manager, `AcceptanceManager`, and the
queryset behind it, `AcceptanceQuerySet` — both importable from
`mvp_compliance.models`. `AcceptanceManager.use_in_migrations` is set, so a
historical `Acceptance` model inside a migration inherits the same guard, and no
migration this package ships writes to one.

When a version an acceptance names is later superseded, the acceptance is
unaffected — it keeps pointing at the exact version the person saw.

`mvp_compliance.exceptions.RecordedAcceptanceError` is what every route above
raises; `mvp_compliance.exceptions.RecordError` is what recording itself raises
when it is refused.

### Outstanding

Whether a person has accepted what is currently in force is a plain question,
asked two ways:

```python
document.is_outstanding_for(user)        # one document
Document.objects.outstanding_for(user)   # every document, as a queryset
```

Asked about a visitor who is not signed in (`AnonymousUser`, with no primary key), every one of
these answers is empty: `is_outstanding_for()` is `False`, `outstanding_for()` and
`enforced_outstanding_for()` name nothing, and `Acceptance.objects.for_person()` is empty. A
page that visitors also see can pass `request.user` without a check.

`is_outstanding_for` is `True` when `user` has not accepted the version currently
in force for that document — whether they never accepted anything for it, or
accepted a version that has since been superseded. `outstanding_for` names every
document in that state, in one query regardless of how many documents exist.

A document with no published version is never outstanding for anybody, because
there is nothing in force to accept. Nor is a notice, whatever it has published:
nobody can accept one, so it is left out of both answers.

```python
notice = Document.objects.create(
    name="Impressum", slug="impressum", kind=Document.Kind.NOTICE
)
notice.versions.create(markdown="# Impressum\n\n...").publish()
notice.is_outstanding_for(user)  # False
```

These answers ignore whether a document is enforced: a document that is not enforced is still
outstanding for everyone who has not accepted it. They do not ignore the kind, because whether a
document can be accepted at all is not a decision a site makes.

### Enforced and outstanding

`Document.objects.enforced_outstanding_for(user)` narrows `outstanding_for(user)` to the documents
whose [`enforced`](#enforcement) is on: the ones a person can be stopped over. It is one query
however many documents exist, and a document with no version in force, a notice, and a document
whose version in force `user` has accepted are left out of it as they are left out of
`outstanding_for`.

```python
cookies = Document.objects.create(
    name="Cookie policy", slug="cookie-policy", enforced=False
)
cookies.versions.create(markdown="# Cookies\n\n...").publish()

cookies in Document.objects.outstanding_for(user)           # True
cookies in Document.objects.enforced_outstanding_for(user)  # False
```

### Account removal

Closing an account is an administrative act, not a statement about the evidence, so by
default an acceptance survives the removal of the account it names:

```python
# settings.py
MVP_COMPLIANCE_ACCEPTANCES_SURVIVE_ACCOUNT_REMOVAL = True  # the default
```

Under the default, deleting a user leaves their acceptances in place — `user` is
cleared to `None`, and `subject` still says whose the record is. **The cost of that
default is real and worth stating plainly: closing an account does not remove what
this package holds about that person.** A project bound by a stricter erasure
requirement sets the setting to `False`, and removing an account then takes that
person's acceptances with it. Either way, removing one account never affects anyone
else's records.

Because the `user` foreign key is cleared on the surviving path, a person's records are
found afterwards by the identifier that outlives it, not by their (now gone) account:

```python
Acceptance.objects.for_person(user)      # while the account still exists
Acceptance.objects.for_subject(subject)  # the same records, by the stored identifier —
                                          # what still works once the account is gone
```

Both come back in the order the acceptances happened. `for_person(user)` is a thin call
through `Acceptance.subject_of(user)` into `for_subject()`, so the two never disagree
about which records belong to whom.

To list what a person agreed to, ask for the acceptances of documents people agree to:

```python
Acceptance.objects.for_person(user).of_agreed_documents()
```

`of_agreed_documents()` is also a method on `AcceptanceQuerySet`, so it follows any other
narrowing. It leaves out acceptances of a notice, each result comes with its version and
document already loaded, and the order is the document's name, then newest published first.
A notice's acceptance, recorded before the document became a notice, is left out only while
it is one: it returns when the document is made one people agree to again. The agreed
documents page in [pages.md](pages.md#what-a-person-has-agreed-to) reads from it.

A new account created with a username an old, removed account once had inherits
nothing: `subject` is derived from the account's primary key, never its username, so
the two accounts are never mistaken for one another.

#### Keeping surviving records findable

`subject` is the account's primary key and nothing else. Once the account row is gone,
nothing in the database maps that number back to a person. A dispute or a request
arrives as a name or an email address in a letter, and neither of them will find the
record.

**A project that keeps acceptances past account removal is responsible for keeping its
own record of whose identifier that was**, in its own table, written when the account is
closed:

```python
# myproject/compliance.py
from django.conf import settings
from django.db import models
from django.db.models.signals import pre_delete
from django.dispatch import receiver

from mvp_compliance.conf import acceptances_survive_account_removal


class ClosedAccount(models.Model):
    """What this project keeps so a surviving acceptance can still be found."""

    email = models.EmailField(verbose_name="email", help_text="The address this account used.")
    subject = models.CharField(
        max_length=255,
        verbose_name="subject",
        help_text="The identifier this person's acceptances carry.",
    )
    closed_at = models.DateTimeField(auto_now_add=True, verbose_name="closed at")


@receiver(pre_delete, sender=settings.AUTH_USER_MODEL)
def remember_closed_account(sender, instance, **kwargs):
    if not acceptances_survive_account_removal():
        return  # The acceptances go with the account, so there is nothing to find.
    email = getattr(instance, instance.get_email_field_name(), "")
    ClosedAccount.objects.create(email=email, subject=str(instance.pk))
```

Then a lookup starts from whatever the letter contains and ends at this package:

```python
subject = ClosedAccount.objects.get(email="someone@example.com").subject
Acceptance.objects.for_subject(subject)
```

This package holds no part of that map, under any setting. What a project may keep about
somebody who asked to be removed, and for how long, follows from its own lawful basis and
its own retention policy — neither of which a reusable package knows. Keeping the map in
the project's own table puts that data where those decisions already apply, and keeps this
package able to say truthfully that it retains nothing identifying about a removed account.

Without a map of some kind, surviving records are unreachable in practice. They exist, they
are complete, and nothing can match them to the person asking about them. That is not a
state worth holding personal data in: a project unwilling to keep the map is better off
setting `MVP_COMPLIANCE_ACCEPTANCES_SURVIVE_ACCOUNT_REMOVAL` to `False` and letting
acceptances go with the account.

The reasoning, and the configurable alternative that was rejected, are in
[ADR 0014](https://github.com/django-mvp/django-mvp-compliance/blob/main/docs/adr/0014-the-project-links-a-surviving-acceptance-to-a-person.md).

### Recording several at once

`Acceptance.objects.record_many(user, versions, request=None, shown=None)` records one person's
acceptance of every version in `versions`, in one write:

```python
Acceptance.objects.record_many(user, [privacy.current, terms.current], request=request)
```

It gives each version what `record()` gives one. A version the person already accepted
is passed over and its record is left exactly as it was, and a draft or a notice's
version raises `RecordError` with nothing in the batch written, the other versions
included. The same subject and time are written for all of them, and the address
follows `MVP_COMPLIANCE_RECORD_IP_ADDRESS` just as it does for `record()`. The cost is one
query to look for a notice and one to write, whether the batch holds one version or fifty,
where a loop over `record()` costs several for each.

Two differences from `record()` to know about:

- It sends no `pre_save` or `post_save` signals, because the rows are written with
  `bulk_create()`. Code that listens for an `Acceptance` being saved will not hear of
  these. `record()` is the route for a project that needs them.
- It needs a database that can ignore conflicts on insert, which is how a version already
  accepted is passed over. SQLite, PostgreSQL, MySQL and MariaDB can. Oracle cannot, and
  `record_many()` raises `NotSupportedError` there.

See [ADR 0022](https://github.com/django-mvp/django-mvp-compliance/blob/main/docs/adr/0022-a-submissions-acceptances-are-written-in-one-batch.md).

It returns the person's acceptances of these versions as the database holds them afterwards. A
version missing from the list was not recorded: MySQL and MariaDB turn more than a duplicate into
a warning when conflicts are ignored, a failed foreign key included, so check the result where it
matters.

### The language and notice shown

An acceptance given on a page that showed translated text also holds what the person was
shown: `language`, the code of the translation they read (for example `de`), and
`translation_notice`, the words of the notice that told them it was a translation and that
the original governs. Both are empty on an acceptance given on the original, and on every
acceptance recorded before they existed, which read as given on the original. Both are fixed
once the acceptance is recorded, like the rest of it, and neither appears in the admin as a
field to edit.

The notice is kept as plain text, never as a reference to a translation catalogue, so a later
change to the wording of the notice changes nothing already recorded. The two are kept
together: a language without its notice, or a notice without its language, is refused by the
database.

`record()` and `record_many()` take them as `shown`, a `TranslationShown`:

```python
from mvp_compliance.models import Acceptance, TranslationShown

shown = TranslationShown(
    notice="This text is a translation. The original, written in English, is the text "
    "you agree to.",
    language="de",
)
Acceptance.objects.record(user, version, shown=shown)
Acceptance.objects.record_many(user, versions, shown=shown)
```

`TranslationShown(notice, language, languages={})` is a frozen dataclass. `notice` and `language` are
both required and an empty one raises `RecordError`. `languages` maps the primary key of a
version to the language of the translation shown for that version's own text, for a page that
showed one version in another language than the rest; `shown.language_for(version.pk)` gives
that language, or `language` for a version not in the mapping. With no `shown`, both fields
are empty.

An acceptance that already exists is returned untouched, so recording again with a different
`TranslationShown` never changes what the first recording kept. `records.produce()` uses the language and
the moment of the acceptance to find, in the translation's history, the wording that was live
when it was given, as [Producing what is held](#producing-what-is-held) describes.

### Optional evidence

An acceptance holds three facts by default: who accepted, which version, and when. The
language and notice shown, above, are added only when the page showed a translation. Nothing
else — it is personal data about somebody who did not ask for it to be kept,
so the package holds none of it unless a project says so:

```python
# settings.py
MVP_COMPLIANCE_RECORD_IP_ADDRESS = False  # the default
```

Turned on, `record()` and `record_many()` also hold the address the request came from,
provided a request is passed to them:

```python
Acceptance.objects.record(user, version, request=request)
Acceptance.objects.record_many(user, versions, request=request)
```

Only `request.META["REMOTE_ADDR"]` is ever read, and never a forwarded header such as
`X-Forwarded-For`. That header is set by the client, so a package that trusted it would
have an evidence field the person the evidence concerns could fill in themselves — worse
than holding nothing. A project running behind a proxy or a load balancer is responsible
for making `REMOTE_ADDR` correct, which is ordinary Django deployment advice and is
solved by middleware the project chooses, not by this package guessing which of several
headers to trust.

The value is stored only when it is an IP address. A scoped IPv6 address (`fe80::1%eth0`), an
empty value or a Unix-socket placeholder is stored as `None`, because PostgreSQL's `inet` column
refuses them and nobody could then record an acceptance.

`record()` called with no `request` — from a management command, a shell session, or a
caller that has no request to hand it — leaves `ip_address` empty even with the setting
on, so nothing has to be invented to satisfy it.

Turning the setting on or off never changes an existing record: `ip_address` is filled
in only at the moment `record()` creates a new row, and an acceptance is never edited
afterwards. A record made before the setting was turned on still holds nothing for that
field, and a record made while it was on still holds what it held once the setting is
turned off again.

### Producing what is held

Everything the package holds about one person, assembled into one answer rather than a
query per document, and one further query in all when any acceptance was given on a
translated page:

```python
from mvp_compliance.records import produce

record = produce(subject)
```

`subject` is the same identifier `Acceptance.objects.for_subject()` takes — an account's
primary key while it still exists, or the identifier a record still carries once it is
gone.

`produce()` returns a frozen `PersonalRecord`. Its `sections` is a tuple of `Section`
objects, one per kind of record the package holds about that person — there is one
today, the acceptances — and each section's `entries` is a tuple of `AcceptanceEntry`
objects, each naming the document, the version accepted and the moment it happened:

```python
entry = record.sections[0].entries[0]
entry.document       # "Privacy policy" — the document's current name
entry.version         # "2026.1" — Version.number
entry.accepted_at     # the moment this acceptance was recorded
entry.ip_address      # the address the request came from, or None
entry.wording         # the HTML stored on that version at publication, in full
entry.language        # "de" when it was given on a German page, else ""
entry.language_name   # "German", or "" for an acceptance given on the original
entry.notice          # the words of the notice shown, as the person read them
entry.translated_wording   # the stored HTML of the German wording live when it was given
entry.translated_summary   # the German summary live when it was given, as plain text
```

An acceptance given on a translated page carries the last four from the translation's own
history: `translated_wording` and `translated_summary` are the wording that had been put live
most recently at or before `accepted_at`, in the language the person was shown. A wording put
live later, a correction made later and a draft are never chosen, so a later correction never
shows as what the person read. A language the site has since stopped offering still gives its
wording. An acceptance given on a translation that has no wording at that moment keeps its
language and notice and has empty wording and summary. Every one of these is `""` for an
acceptance given on the original.

Each entry's `wording` is `Version.html` exactly as it was stored at publication — never
rendered again here, and never the current wording of a document whose version has since
been superseded. `produce()` reads the field; it never calls the renderer, so a later
change to `MVP_COMPLIANCE_RENDERER` or its allow list cannot alter what an entry shows for
an acceptance already recorded. A person with acceptances of several versions of one
document gets each entry carrying that version's own wording, never another's.

Every acceptance held for that person appears, including several acceptances of the same
document over time, and nothing belonging to anybody else. A person the package holds
nothing about still gets a normal answer rather than an error or an empty screen:

```python
produce("nobody-the-package-has-ever-heard-of").is_empty  # True
```

Producing an answer only reads — it writes nothing, and it reads no clock, so producing
the same answer twice with no change to the records gives an equal answer back.
