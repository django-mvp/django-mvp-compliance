# django-mvp-compliance

Privacy policies, terms, user agreements and notices for
[django-mvp](https://github.com/django-mvp/django-mvp) projects, written and published from
the database, with a record of who accepted which version and when.

A legal document gets reworded on advice, and the day it changes you need two things at once:
the new text in front of people, and proof of what the old text said to everyone who agreed to
it. So the documents live in the database. They are written in Markdown, published as ordinary
pages on the site, and a published version never changes again. A correction is a new version,
and the record of an agreement points at the exact version a person saw.

## How it fits with django-mvp

The package renders on django-mvp's app shell and expects it. Its document pages are ordinary
django-mvp pages, built from django-cotton components with daisyUI classes, so they follow your
theme. It adds a **Privacy** group to django-mvp's Account Center, where a signed-in person sees
the documents they agreed to, takes a copy of their data and deletes their account. See
[URLs, menu entries and components](reference/urls-and-components.md).

## Where to look

- [How to install and set up the package](developer/install-and-set-up.md) takes a django-mvp
  project to documents served as pages, and points to each optional part.
- [How to use the demo](how-to/use-the-demo.md) is where to start in the demo project: who to
  sign in as, and what each account shows.
- [Writing and publishing a document](authoring.md) and [Data model](models.md) cover the
  documents themselves, in the admin and in code.
- [Pages](pages.md) and [Enforcement](enforcement.md) cover what a visitor and a signed-in
  person see, and how the site asks a person to agree.
- [Settings and system checks](reference/settings.md) lists every setting with its default and every check.
- [Announcing a publication](announcing.md) and
  [Producing everything held about a person](disclosure.md) cover what the package tells your
  code, and what it can produce about one person.
- [How to offer a document in your readers' languages](developer/offer-a-document-in-your-readers-languages.md)
  covers showing a translation to readers in their own language, with the original one step away.
- [URLs, menu entries and components](reference/urls-and-components.md) lists every address the
  package mounts, its Account Center entries, its components and its template tag.
- The how-to guides cover a person's own data: declaring what the project holds about them, and
  letting them delete their account.
- [Why translations are not built on a translation package](explanation/why-translations-are-not-built-on-a-translation-package.md)
  explains why the package has its own translation model rather than django-parler or
  django-modeltranslation.

```{toctree}
:hidden:

developer/install-and-set-up
how-to/use-the-demo
```

```{toctree}
:caption: Documents
:hidden:

authoring
models
announcing
developer/offer-a-document-in-your-readers-languages
reference/settings
reference/urls-and-components
```

```{toctree}
:caption: Pages
:hidden:

pages
enforcement
```

```{toctree}
:caption: A person's data
:hidden:

disclosure
how-to/declare-what-the-project-holds-about-a-person
how-to/delete-an-account
```

```{toctree}
:caption: Background
:hidden:

explanation/why-translations-are-not-built-on-a-translation-package
```
