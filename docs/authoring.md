# Writing and publishing a document

Documents live in the database rather than in the codebase so that changing one needs no
engineer, no pull request and no deployment. This is the surface that makes that true: the
Django admin, under **Compliance**.

Whoever is responsible for the wording is not assumed to be a developer, to be an employee, or
to know Markdown.

## The editor

`MarkdownEditorWidget` turns the version's `markdown` field into an editor with formatting
controls, so no syntax has to be typed. It offers seven of them and nothing else:

- a heading control that steps through levels 2, 3 and 4, then back to plain text
- bold and italic
- bulleted and numbered lists
- links
- block quotes

Headings start at level 2 (`##`). The document's page shows the document's name as its title, the
page's only level-1 heading, so a version that starts with `# Privacy policy` gives the page the
name twice. The heading control never writes a level-1 heading, and the field's help text says the
same. A published version can never be corrected, so this is worth checking before publishing.

There is no control for an image, an embed, a table, a tag or raw HTML. A legal document is
structured prose, and every control offered is one somebody has to be supported in using.

What gets stored is ordinary Markdown either way, so an author who prefers to type it is not
obstructed:

```python
from mvp_compliance.models import Document, Version

privacy = Document.objects.get(name="Privacy policy")
Version.objects.create(document=privacy, markdown="## What we collect\n\nYour email address.")
```

The toolbar is declared on the widget and travels to the page as data. Every control it offers
survives the sanitiser the package applies at publication, and a test asserts that in both
directions — each control's output survives, and content outside the allow list is removed — so
no button can produce something publication would silently strip.

### Changing what the editor offers

Subclass the widget, change `TOOLBAR`, and point the form at your subclass. A control added
there needs a matching icon rule in `markdown-editor.css`, because the editor library ships no
icons of its own.

Adding a control whose output the sanitiser removes is the mistake worth guarding against. If
you widen the toolbar, widen `MarkdownRenderer.allowed_tags` to match, or the extra button
produces wording that vanishes at publication.

## The form

`VersionForm` is what the admin posts. It exposes exactly three fields, `document`, `markdown`
and `summary`, because those are the only ones an author supplies.

The `html` a reader is served is produced once by `Version.publish()` and is the record of what
somebody was shown, so it is never something a form can write. `number`, `status`,
`published_at` and the publisher belong to the package for the same reason.

## Saying what changed

A version's **Summary** says, in a sentence or two, what is different from the version before.
It is for the person who agreed to an earlier version and is now asked to agree again, so they
can tell what they are agreeing to without reading the whole document a second time. It is
optional: a version published without one shows none.

The summary is plain text. Line breaks are kept and nothing else is formatted, so it is shown as
written and needs no rendering at publication. It is part of the version: written while the
version is a draft, published with it, and never changed afterwards, exactly like the wording.
A summary that turns out to be wrong is corrected the same way as the wording, by publishing
another version.

Where a person sees it is described under
[Asking a person to agree](pages.md#asking-a-person-to-agree).

## Reading it back before publishing

Publishing cannot be undone, so the last look before it has to be accurate.

Each version has a preview at its own address in the admin, linked from the version's page. It
shows the rendering a reader will be served — produced by the same rendering publication uses,
not by the editor's own inline display.

The distinction matters and the page says so on its face. The editor renders formatting as you
type, which helps while writing, and it knows nothing about the sanitiser. The preview is the
real output. Content the allow list removes is shown removed, so the loss is visible before
publication rather than discovered afterwards, when it cannot be corrected.

A preview shows what is **stored**, not what is currently in the editor. Save, then preview.
That way what the preview showed and what publication stores cannot disagree.

For a version that has already been published, the preview shows the HTML stored on the row
rather than rendering it again, because that stored output is the evidence of what a person was
shown. Upgrading the Markdown library or changing the allow list does not alter it.

## Publishing

Publishing needs its own permission, `publish_version`, and its own step: a version's change
page offers a **Publish** link once it is a draft, to whoever holds it. There is no other route
— no changelist action, no field, no checkbox saves and publishes at once.

The link leads to a confirmation page before anything happens. It names the document and
version, shows the rendering about to go live and the summary when there is one, and says plainly that the wording cannot be
changed afterwards and that a correction is published as another version. It also says what
publishing will do: which version it replaces, that on a site that has switched the agreement
check on everyone signed in will be asked to agree to it before they can continue (when the
document is enforced and is one people agree to, not a notice), and, for a version locked for
translation, which languages go live with it. Publishing happens
only when that page is posted. Following its **Back** link instead leaves the draft untouched.

Locking, returning to a draft and putting a translation live have the same kind of page, built
the same way. Each checks its own permission first, then that the caller may view the row, so
somebody who holds only `publish_version` is refused (403) without learning which versions exist or
what a draft says; the page is no way round the view permission. A page for something the
version's standing no longer allows, such as returning a published version to a draft, is not
offered: the caller is sent to the version's page with a message. The breadcrumbs read Home,
the app, Versions, the version, then the action.

Publishing records who did it: the account signed in when the confirmation is posted becomes the
version's publisher. A published version's page shows **Published by** beside **Published at**,
and both lists show it too — the version list for every version, the document list for the
version in force. If that account is later removed, the version says "Account removed";
a version with nobody recorded says "Unknown publisher".

A successful publication returns to the version's page with a success message. Your own code
can react to it through the `version_published` signal (see [announcing.md](announcing.md)); a
receiver that fails changes nothing the person publishing sees.

`Version.publish()` refuses a version that is not a draft, and one whose rendered output is
empty once whitespace is stripped. Both refusals reach the person publishing as a message on
the page they return to, not as a traceback.

Once a version is published, its change page in the admin offers nothing to edit. Its wording,
its summary and its publisher never change, and all three are readable in full. The wording
is shown as a reader is served it, rendered, under "Wording a reader is served", never as escaped
source. Django serves its own read-only page — not a form with disabled fields, and not one whose
save is silently refused.

An editor who is typing while somebody else locks or publishes the draft is not met with a bare
403. Their save is answered with a redirect to the version's read-only page and a message that the
version was locked or published while they were editing, with what they wrote kept in the message
so it can be copied out. Nothing they wrote is saved.

## Locking a version for translation

A site that offers its documents in more than one language needs the wording to hold still while
it is translated. A draft's page offers **Lock for translation** to whoever holds
`publish_version`. The link leads to a confirmation page, and locking happens only when that page
is posted.

A locked version is **pending**. Its document, wording and summary can no longer be edited, and its
page is read-only. It is still a draft in every other respect: it has no number, no standing, no
rendering is stored, readers are never served it, and it can still be discarded, which takes its
translations with it. Publishing a pending version works exactly as publishing a draft does.

To change the wording again, use **Return to draft** on the pending version's page. It asks for
confirmation too. Every translation of it that was put live goes back to a draft with its wording
kept, so each is read against the corrected text before it goes live again.

Locking is refused, with a message on the page, when the version renders to nothing or says
exactly what the version in force already says. See [models.md](models.md#the-pending-state) for
doing the same from code.

## Translating a version

The translations a site offers are the languages in its `LANGUAGES` setting other than its main
language, `LANGUAGE_CODE`. A site that sets neither offers none, and none of this appears. The demo
project sets `LANGUAGES` to English and German:

```python
# settings.py
LANGUAGE_CODE = "en"
LANGUAGES = [("en", "English"), ("de", "German")]
```

A pending or published version's page lists **Translations**, one row for each offered language,
with a link to the translation or to add one. A version that is still a draft has none, because
there is nothing fixed yet to translate. **Missing a translation** on the versions list narrows it
to the versions that lack a current translation in some offered language, or in one language when
that is chosen.

A translation in a language the site stops offering is kept. This happens when the language is
taken out of `LANGUAGES`, or when `LANGUAGE_CODE` changes so that it becomes the main language.
Its row is listed after the offered languages with no **Add** or **Correct** link, and says why:
"The site no longer offers this language." or "This is now the site's main language." The
translation's own page says the same under **Language offered**.

The add page for a translation is opened from that row, and says which version and language it is
for. A translation has a Markdown field, with the same editor as a version, and a summary field
when the version has a summary to translate. It starts empty, or from the current wording when
the page is correcting one.

### What governs

The version's own wording governs. A translation is a wording of a version, offered to readers who
prefer another language, and it is not what anyone accepts: an acceptance points at the version,
and nothing about a translation changes it. Translating a document does not make a site compliant
with anything, and putting a translation live is a decision somebody makes about the wording, not
a check the package performs.

`TranslationForm` is what the translation page posts, importable from `mvp_compliance.forms`. It
carries `version` and `language` as hidden fields on the add page, taken from the address that
opened it, and `markdown` with the same editor widget as a version. It drops `summary` when the
version has none to translate. On a draft's own page `version` and `language` are not fields at
all, since a wording does not move to another version or language. The languages are read when the
form is built, so a change to `LANGUAGES` applies from the next request.

### Putting a translation live

A translation is written as a draft, and each draft has a preview, at its own address, that shows
the rendering a reader will be served. **Put live** leads to a confirmation page, and the wording
goes live only when that page is posted. It needs its own permission, `publish_translation`.

Putting a translation live on a pending version records it as current, but no reader is served it
until the version itself is published. That is what **live** means in this package: a translation's
current wording once its version is published. A translation put live on a version already
published is live at once.

A translation is refused, with a message on the page, when its language is no longer offered, when
it renders to nothing, when it has a summary the version lacks, or when it says exactly what the
current wording already says.

### Correcting a translation

A wording that has been live never changes. A correction is a new wording for the same version and
language: use **Correct** on the language's row, and the new draft starts from the
current wording. When it is put live it replaces the current wording, which is kept as superseded,
readable in full, with the moment it was put live and who put it live. Neither is removed, and
nothing can delete it.

Putting a translation live records who did it, shown as **Put live by**, and removing that account
later leaves "Account removed" in its place, as for a version's publisher.

### From code

Everything the admin does to a translation can be done from code, with the same rules and the same
results. A refused call raises the package's own exception and writes nothing: `TranslationError`
when a translation cannot be created, and `PublishError` when it cannot be put live.

A site that keeps its translations somewhere else can connect to the signal sent when a version
becomes pending, add the translations and put them live:

```python
from django.dispatch import receiver

from mvp_compliance.models import Translation, Version
from mvp_compliance.signals import version_pending


@receiver(version_pending, sender=Version)
def translate(sender, version, by, **kwargs):
    translation = Translation.objects.create(
        version=version, language="de", markdown="Hallo Welt"
    )
    translation.publish()
```

The translation is current as soon as it is put live, and is served once the version is published.
Nobody is named as having put it live unless the call names an account:
`translation.publish(publisher=user)`. A correction is another `Translation.objects.create()` for
the same version and language, put live the same way. The earlier wording is kept as superseded.

Connect the receiver somewhere that runs at startup, such as an `AppConfig.ready()`. The other
signals, and what each carries, are listed in [announcing.md](announcing.md#every-signal).

A data migration takes the model from `apps.get_model("mvp_compliance", "Translation")`, as any
migration does, and never imports the model from `mvp_compliance.models`, which would tie the
migration to a schema that later migrations change. The historical model carries the queryset
refusals, so `update()`, `delete()` and a bulk upsert of a wording that has been live are refused
there as everywhere. `save()` and `publish()` carry no rules in a migration: nothing checks that
the version can be translated, and nothing renders a wording when it is put live. See
[the decision record](https://github.com/django-mvp/django-mvp-compliance/blob/main/docs/adr/0004-migrations-are-the-one-route-immutability-cannot-close.md).

## Starting the next version from the one in force

Most rewordings are edits to what is already there rather than a rewrite from nothing, so a
version that is currently in force offers a **Start the next version** link on its own change
page, next to Preview. It opens the version add form with that document already chosen.

A document with nothing in force has no such page to start from, which is always the case for a
new document and for every declared document when it is first created. Its own change page, and
its version history (the versions list narrowed to it), offer **Write a new version** instead,
which opens the same add form with the document chosen. Both offer it only to someone with
`add_version`.

`VersionAdmin.get_changeform_initial_data()` reads the document named in the query string and,
when it has a version in force, hands that version's Markdown to the form as an initial value,
so the new draft opens with the current wording already in the box, ready to be edited. A
document with nothing published yet opens the box empty, which is the ordinary case for a new
document. The summary always starts empty, because it describes the change the new version
makes and not the one before it.

The version the wording came from is never opened for writing. The initial value populates a
new, unsaved form; nothing on the server writes to the version it was read from, and
`Version.save()` would refuse a write to a published row regardless.

A document's own change page offers **View current version**, leading to that page when one
exists, and **Version history**, leading to the versions list narrowed to this document with
`VersionAdmin.list_filter`.

## Choosing the slug

The slug is the document's identifier in its address, such as `privacy-policy` in
`/legal/privacy-policy/`. When you add a document, the admin suggests one from the name as you
type. Edit it before you save if you want something shorter: lowercase letters, digits and
single hyphens only.

The name can be reworded at any time. The slug cannot, once the document's first version is
published: the change page then shows it read-only, because an address that people may have
linked to must keep working. Settle it before the first publication. See
[models.md](models.md#when-the-slug-is-fixed).

## Documents people agree to, and notices

Every document is one of two kinds, and the **Kind** field on its form says which.

- **Agreed to** is the default. Choose it for a document people are asked to agree to, such as a
  privacy policy or terms of use. Leave the field alone and this is what you get.
- **Notice** is for a document that is published to be read and never accepted, such as an
  impressum. A notice is written, previewed and published exactly like any other document and has
  a page of its own, but nobody is ever asked to agree to it, and its page never says that the
  reader agreed to it.

Pick the kind when you add the document. You can change it later, at any time, on the document's
own page, whether or not it has published versions. Changing the kind touches nothing else: no
version is edited, renumbered or unpublished, and no recorded acceptance is changed or removed.
The people asked to agree are the only thing that changes.

What that means for acceptances already recorded:

- **Agreed to → Notice.** Every acceptance recorded so far stays on record, and still appears in
  what the package holds about the person who made it. The document is no longer outstanding for
  anybody, and nobody can accept another version of it.
- **Notice → Agreed to.** The document counts again towards what people still have to accept.
  Somebody who accepted the version now in force, including before it became a notice, has nothing
  outstanding for it. For everyone else it is outstanding, the same as any newly published document.

Changing the kind needs the same permission as changing anything else about the document. See
[models.md](models.md#the-kind) for changing it from code.

### Whether a document is enforced

The **Enforced** field on the same form says whether a person who has not accepted the document
can be stopped until they do. It is on when you add a document, so leave it alone for a privacy
policy or terms of use, and turn it off for a document that is published and offered but never
required, such as a cookie policy.

Turning it off does not take the document out of what a person is asked to agree to, and a notice
is never stopped over whatever the field says. You can change it at any time, whether or not the
document has published versions, and it touches nothing else: no version is edited and no recorded
acceptance is changed or removed. See [models.md](models.md#enforcement) for changing it from code.

## The documents list

Documents in the admin changelist are more than a list of names. Beside each name, its **Kind**,
so a notice is easy to tell from a document people agree to, and whether it is **Enforced**. Then
the version in force, linked to its own page, or a plain **No version in force** for a document
that has never published anything — the ordinary state for a new document, never treated as a gap. How long that
version has been in force. And how many versions the document has published — current and
superseded together, since both were once live, and a draft never counted, because a draft has no
legal standing to be one of them.

The list narrows by **Kind** and **Enforced**, and searches by name or slug. On a notice,
**Enforced** is read-only, since it never applies to one.

The list costs the same number of queries whether it shows one document or a hundred:
`DocumentAdmin.get_queryset()` annotates the published count once and fetches every version in
force in a single prefetch, rather than asking the database once per row.

A new version whose wording is identical to the one in force is refused **at publication**, not
when it is saved. Saving such a draft is harmless — it has no standing and can be edited or
thrown away. Publishing it is the act that would supersede a wording with its own copy.

Publication is also the only moment the question has a settled answer. A draft that duplicates
today's version in force is not a duplicate once somebody else publishes another one, so a draft
saved weeks ago is judged against whatever is in force when it goes live rather than against
whatever was in force when it was written.

The comparison ignores two differences neither of which a reader would see: the carriage returns
a browser stores with a text area's content, and a trailing newline. Restoring an earlier wording
is still allowed, because the comparison is against the version in force and nothing else — that
is how this package goes back to something a superseded version said.

The refusal reaches whoever is publishing as a message on the page they return to, alongside the
two `Version.publish()` already raises.

## Who can do what

Reaching any of this needs the permissions on `Version` that Django creates — `view_version`
and `change_version` for reading and writing, `add_version` to start one. A request without
them reaches nothing at any address the package serves, and a document with no published
version is invisible to a visitor.

A version can only be added from a document: `VersionAdmin.has_add_permission()` refuses a
request that names none, so the full versions list offers no add control and a bare request for
the add form is refused regardless of `add_version`. The add form is reached from a document:
**Start the next version** on the page of the version in force, or **Write a new version** on the
page or the version history of a document with nothing in force.

A document's own page needs `change_document`. Once the document has a published version,
changing its kind or switching **Enforced** off also needs `publish_version`, because either
decides who is asked to agree and who the agreement check stops: without it, the kind is shown
read-only, and so is **Enforced** while it is on. Switching **Enforced** on, and both fields on a
document with nothing published, need only `change_document`. See
[the decision record](https://github.com/django-mvp/django-mvp-compliance/blob/main/docs/adr/0033-a-published-documents-kind-and-enforcement-need-the-publish-permission.md).

Translations have their own permissions on `Translation`, the ones Django creates:
`view_translation` and `change_translation` for reading and writing, and `add_translation` to
start one. A translator also needs `view_version`: a version's page is where the links to add and
correct a translation are, and `view_version` grants nothing beyond reading versions. Putting a translation live needs `publish_translation`, which no other permission
stands in for, and which is separate from `publish_version`.

Locking a version for translation and returning it to a draft need `publish_version`, because each
decides what the version may come to say to a reader. Discarding a draft or pending version needs
only `delete_version`, and takes its translations with it without asking for any translation
permission. A translation that has been live cannot be deleted by anybody.

See [Permissions](https://github.com/django-mvp/django-mvp-compliance/blob/main/README.md#permissions) in the README for `publish_version` and `publish_translation`, which are
deliberately separate from the permissions above.
