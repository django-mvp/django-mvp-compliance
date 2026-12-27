# FS-005: Comparing two versions of a document

**Serves**: G3 (A user who has not accepted the current version is asked to before they continue)

Anyone reading the site, signed in or not, can compare two published versions of the same document. The comparison is one text, the newer version's, with the words added since the older version and the words removed from it marked where they occur, word by word, keeping the headings, paragraphs, lists and links of the text. It names both versions with their numbers and the dates they were in force, links to each one's page, and lives at an address built from the document and the two version numbers, `<prefix>/<slug>/compare/?from=<number>&to=<number>`, which keeps showing the same comparison for good because both versions are published and never change. A reader reaches it from a document's page, by choosing another published version to compare with the one being read, and a superseded version offers its comparison with the version in force directly. A developer links to a comparison by its URL name from the project's own templates and emails, or builds one in code. The comparison is computed from the HTML each version stored at publication, on each request, and never stored (ADR 0030). Drafts are never compared, and two different documents never are. The offers on the agree page and in the account area are FS-008 and FS-009, and replacing the page's template is FS-014.

## User stories

### US-1 — A visitor compares two published versions of a document — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a comparison of two published versions, **When** a visitor who is not signed in reads it, **Then** every word that is in the newer version and not the older is marked as added, every word that is in the older version and not the newer is marked as removed, each where it occurs in the text, and no word that both versions share is marked.
2. **Given** two versions that differ by one word in a long paragraph, **When** they are compared, **Then** that word is marked and the rest of the paragraph is not.
3. **Given** a comparison, **When** it is read, **Then** it names the document and both versions, each with its number and the dates it was in force, says which is the older and which the newer, and links to each version's own page.
4. **Given** a comparison asked for with the newer version first, **When** it is shown, **Then** it is the same comparison as with the older version first: what was added is always what the newer version has and the older lacks.
5. **Given** a comparison's address, **When** it is opened again after newer versions of the document have been published, **Then** it shows the same comparison as before.
6. **Given** a document with two or more published versions, **When** a version is compared with itself, or with a version whose words are the same once tags and whitespace are set aside, **Then** the page says that the two have no differences, marks nothing and shows the text unmarked.
7. **Given** a comparison's address naming a draft, a version of another document, a number no version has, or a document that does not exist or has nothing in force, or missing either number, **When** it is opened by anyone, staff included, **Then** the response is "not found".
8. **Given** a document with a single published version, **When** any comparison of it is opened, its version with itself included, **Then** the response is "not found".
9. **Given** two versions whose differences include a heading, a list item or a link, **When** they are compared, **Then** the structure of the text survives in the comparison and the change is marked within it, and a paragraph or list item removed whole is shown removed whole, with its own element.
10. **Given** a comparison, **When** it is read with assistive technology or without colour, **Then** what was added and what was removed can still be told apart: each mark starts with a hidden "Added:" or "Removed:" label, and an addition is underlined and a removal struck through.
11. **Given** a stored version holding text that looks like markup, written as text, **When** it is compared, **Then** it stays text, and the comparison holds no tag that neither version holds apart from the marks.
12. **Given** two versions that differ only in whitespace or line breaks, **When** they are compared, **Then** nothing is marked.
13. **Given** a paragraph moved from one place to another, **When** the two versions are compared, **Then** it is shown removed where it was and added where it is now.
14. **Given** two versions of about 15,000 words each, differing throughout or sharing nothing, **When** they are compared, **Then** the comparison answers in under a second, and an element of more than 2,000 words is marked removed and added whole.
15. **Given** a project that has written no template for the comparison, **When** it is opened, **Then** it renders inside the django-mvp shell, with the list of documents beside it.
16. **Given** a document with many published versions, **When** a comparison of it is served, **Then** the number of database queries is the same as for a document with few, and no Markdown is rendered, even when the renderer fails.

### US-2 — A visitor chooses the two versions to compare — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a document with two or more published versions, **When** a visitor reads any version on the document's page, **Then** a "See what's changed" dropdown beside the version switcher lists every other published version, each linking to its comparison with the version shown, without typing an address.
2. **Given** a superseded version on the document's page, **When** it is read, **Then** its replaced notice offers its comparison with the version in force directly, under "See what's changed".
3. **Given** a document with a single published version, **When** its page is read, **Then** no comparison is offered.
4. **Given** a document with drafts as well as published versions, **When** its page is read, **Then** no draft is offered for comparison.
5. **Given** a comparison, **When** it is read, **Then** a "From" and a "To" dropdown list the document's published versions, each choice leading to the comparison with that version on that side.
6. **Given** a document's page, **When** comparisons are offered on it, **Then** the number of database queries is what it is without them, and does not grow with the number of versions.

### US-3 — A developer links to a comparison by its URL name — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a document's slug and two version numbers, **When** a developer links to `{% url 'mvp_compliance:comparison' '<slug>' %}?from=<number>&to=<number>`, or reverses the name in code and adds the two numbers, **Then** the link opens that comparison.
2. **Given** the comparison's address, **When** it is built, **Then** it is nested under the document's slug, `<prefix>/<slug>/compare/`, so no document's slug can take it.
3. **Given** an email that links to a comparison, **When** the link is built with `reverse()` and the site's address put in front of it, **Then** it opens the same comparison as on the site.

### US-4 — A developer builds a comparison of two versions in code — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** two published versions of one document, **When** `Comparison.of()` is called with them in either order, **Then** `older` is the one published first and `newer` the one published last.
2. **Given** a comparison, **When** `same` is read, **Then** it is true when the two versions' words are equal once tags and whitespace are set aside, including when only a link's address changed, and false when a word changed.
3. **Given** a comparison, **When** `html()` is called, **Then** it returns the newer version's text with `<ins>` and `<del>` around the words that differ, safe to place in a template as it is, every element closed in order.

## Behaviour

### The address

`mvp_compliance:comparison` is `<prefix>/<slug>/compare/?from=<number>&to=<number>`, served by `ComparisonView`, and listed ahead of the document's own route. `from` and `to` are the numbers of two published versions of the document, in either order. `ComparisonView.get()` reads the document from `Document.objects.in_force()` and its published versions once, with `with_replaced_at()`, newest first, and answers "not found" to everybody when the slug names no document in force, the document has fewer than two published versions, or `from` or `to` is missing or names anything but one of those versions. A draft has no number, so it cannot be named. There is no address that compares without naming both versions.

### What the page shows

The title is the document's name and the lead is "Changes from v<older> to v<newer>"; the breadcrumb trail leads to the document's page, then "Compare versions". Two dropdowns among the actions, "From v<older>" and "To v<newer>", list every published version. A card names "Older: v<number>" and "Newer: v<number>", each "In force from <date> to <date>" or "In force since <date>", with a "Read v<number>" link to its `?version=` address. When the two read the same (`Comparison.same`), an information alert says "You are comparing a version with itself, so there is nothing to mark." or "v<older> and v<newer> have the same wording.", and the newer text is shown unmarked. Otherwise a key reads "Added text is in v<newer> only. Removed text was in v<older> only." and the marked text follows. The list of documents sits beside it, as on the document's page (FS-004). `mvp_compliance/static/mvp_compliance/comparison.css`, linked from this page only, underlines an addition and strikes through a removal in the theme's success and error colours.

### How the comparison is made

`Comparison.of(first, second)` orders two versions by `published_at`. `html()` works in two passes over the stored HTML with the standard library's `difflib.SequenceMatcher`: the texts are split into top-level elements (a list opened into its items) and matched by their words; within a range that differs, each newer element is paired with the first of the next `window` (8) unpaired older elements at least `similarity` (0.5) alike by its words, and the two are compared word by word. An unpaired element is added or removed whole with its own markup; an element with no words is never paired; an element of more than `longest` (2,000) words is removed and added whole. Whitespace left unchanged between two changes is folded into them, so a rewritten phrase reads as one removal and one addition. The output is built only from tokens of the two stored texts, which passed the sanitiser at publication, plus `<ins>` and `<del>`, each opening with a hidden, escaped, translated label (`sr-only`); removed words' tags are dropped and added words' tags kept outside the mark, so every element stays balanced. Tags are matched quote-aware. A removed table cell's words are shown beside the table. `same` compares the words of each element, tags and whitespace set aside.

### Where a comparison is offered

On a document's page (FS-004), a "See what's changed" dropdown beside the version switcher lists every other published version when there are two or more, and a superseded version's notice has a "See what's changed" button to its comparison with the version in force. Every link that opens a comparison says "See what's changed", with no version numbers; the comparison names them. The agree page offers the comparison between the newest version a person accepted and the version they are asked about (FS-008), and the account area's list the comparison between the newest version they accepted and the version in force (FS-009). The staff page about a person offers none (FS-010), and a person's copy of their data carries none (FS-012).

### Nothing stored, and the same for everyone

A comparison is computed on each request and never stored: both versions are immutable, so the same two always give the same result, and a comparison is evidence of nothing. It is the same for every reader; who is reading only changes which comparison is offered. A comparison is never presented as the wording anybody agreed to; the version's own page is that record. Every string is translatable, the package ships an English catalog, the versions' wording is compared as stored, and no string says a site is compliant.

## Decisions

Full reasoning, rejected alternatives and history: [decisions.md](decisions.md). Research: [research.md](research.md). The maintainer's notes on the prototype: [planning-notes.md](planning-notes.md).

- **What is compared is the HTML stored at publication**, never the Markdown, and nothing is added to it but the marks (ADR 0030).
- **Changes are marked word by word**; a moved paragraph shows as removed and added.
- **Only published versions of one document are compared**; drafts never are (ADR 0030).
- **The older is always the one published first**, whichever order the address gives.
- **The address always names both versions**, so it keeps meaning the same thing.
- **A comparison is public and never stored** (ADR 0030).
- **The standard library does the work**, with a window that bounds the cost (ADR 0030).
- **Every link to a comparison reads "See what's changed"**.
- **The staff page about a person offers no comparison**; the maintainer ruled it out on the prototype.

## Out of scope

- The document's page, the version switcher and the replaced notice that carry the links: FS-004.
- The comparison offered on the page asking a person to agree, and the summaries of what changed shown there: FS-008.
- The comparison offered in the account area's list of what a person agreed to: FS-009.
- The staff page about a person, where each acceptance's version links to the admin instead: FS-010.
- The email to the site's users, which links to the comparison with the version replaced: FS-006.
- Replacing the comparison's template, and what it is given: FS-014.
- Comparing a draft with the version in force while it is written, comparing two different documents, and comparing translations: not part of the package.
- Caching a comparison: issue https://github.com/django-mvp/django-mvp-compliance/issues/211.

## Code

- `mvp_compliance/comparison.py` (`Comparison`, `Comparison.of`, `same`, `html`, `similarity`, `window`, `longest`, `TOKEN`, `blocks`, `pair`, `words`, `merged`, `mark`, `mark_run`, `removed`, `added`)
- `mvp_compliance/views.py` (`ComparisonView`, `ComparisonView.get`, `pick`, `get_page_title`, `get_page_lead`, `get_breadcrumbs`, `get_context_data`)
- `mvp_compliance/urls.py` (URL name `comparison`, ahead of `document`)
- `mvp_compliance/templates/mvp_compliance/comparison.html`, `mvp_compliance/templates/mvp_compliance/document_detail.html` (the "See what's changed" dropdown and the replaced notice's button)
- `mvp_compliance/static/mvp_compliance/comparison.css`
- `mvp_compliance/models.py` (`DocumentQuerySet.in_force`, `VersionQuerySet.published`, `VersionQuerySet.with_replaced_at`)
- `mvp_compliance/locale/en/LC_MESSAGES/django.po`
- Docs: `docs/pages.md` (Comparing two versions, The address), `README.md`, and `docs/adr/0030-a-comparison-is-computed-from-the-stored-html-and-never-stored.md`
