# How to use the demo

The repository holds a demonstration project, `demo/`, for looking at the package in a browser
while it is being built. Its pages are this documentation, and every state the package can be
in is seeded, with an account to sign in as for each one.

## Running it

```bash
uv sync
uv run python manage.py migrate
uv run python manage.py seed_demo
uv run python manage.py build_docs
uv run python manage.py runserver 0.0.0.0:8021
```

`seed_demo` rebuilds the documents, their versions and the accounts, and can be run again at any
time to start over. `build_docs` builds these pages. Run it again after editing a page under
`docs/`, then reload.

## Accounts

The password for every account is `password`.

| Sign in as | Can do |
|---|---|
| `editor.user@example.com` | Write, preview and discard versions. Cannot publish. Reaches the admin without agreeing to the documents first. |
| `publisher.user@example.com` | Everything the editor can, and publish. |
| `super.user@example.com` | Everything, including the rest of the admin. |
| `staff.user@example.com` | Reach the admin and nothing in this package. Is asked to agree to the documents first, like any other signed-in person. |
| `translator.user@example.com` | Read versions, write translations and put them live, and nothing else. Reaches the admin without agreeing first. |
| `disclosure.user@example.com` | Staff who may produce everything held about a person, and nothing else. It is the only way to that page short of the superuser. |
| `regular.user@example.com` | Not staff. Cannot reach the admin at all. Has agreed to nothing. |
| `veteran.user@example.com` | On the site since it opened: 49 acceptances, forty of them of one document. |
| `acceptor.user@example.com` | Agreed to the privacy policy twice and the terms once. All of it is in force. |
| `newcomer.user@example.com` | Agreed to the terms of use, and to the privacy policy on a page shown in German. |
| `returning.user@example.com` | Agreed to the privacy policy before it was reworded, and not since. |
| `longstanding.user@example.com` | A long history across four documents, and one more that has since become a notice. |
| `monitoring.user@example.com` | Has agreed to nothing and is never stopped, because the demo's settings name it. Agreeing to a document records one like anybody else. |
| `support.user@example.com` | Has agreed to nothing and is never stopped, because its group holds the permission to continue without accepting. Remove the permission from the group in the admin and its next request is stopped. |
| `lapsed.user@example.com` | Agreed to early versions of two documents and nothing since, so the page that asks offers a comparison for those two. |
| `leaving.user@example.com` | An account to delete on the **Delete account** page. Made again, with an upload and every document accepted, each time `seed_demo` runs. |
| `leaving.nameless@example.com` | The same, with no email address, so the page asks for its username. |
| `undeleted.user@example.com` | An account the demo refuses to delete, so the failure can be looked at. |

## Documents

The documents and their versions are written in the admin, under **Compliance**, at `/admin/`.
A visitor reads the version in force at `/legal/<slug>/`, and a document with nothing published
is not found. The demo's settings declare four documents its pages link to: the privacy policy,
the terms of use, the impressum and the accessibility statement.

| Document | What it holds |
|---|---|
| Privacy policy | Two published versions, one in force and one superseded. |
| Terms of use | One version, in force, and a next version locked for translation, with German put live and French still a draft. |
| Impressum | A notice with one version in force. People read it and are never asked to agree to it. |
| Community guidelines | Five published versions over three years, under a long name. |
| Membership terms | Forty published versions since 2013. |
| Delivery information | Agreed to once, then made a notice. |
| Cookie policy | A draft and nothing published. |
| House rules | Not enforced, and published by an account that has since been removed. |
| Accessibility statement | A notice reworded twice, for comparing versions. |
| Open source licences | A long notice with two versions changed throughout. |
| Acceptable use | No versions at all. |

## Translating a version

A site offers the languages in its `LANGUAGES` setting, and the demo offers English, German and
French, with English as its main language. A draft is locked for translation in the admin, a
wording is written for each language from the version's page, and a translation is put live on
its own page. The privacy policy in force has a German wording corrected once and no French one.
The terms of use have a next version locked for translation, with German put live and French
still a draft. The impressum has a German wording and a Spanish one in a language the demo no
longer offers, and the cookie policy's draft can be locked. See
[Writing and publishing](../authoring.md#translating-a-version).

## Reading in another language

The demo chooses a reader's language from the language switcher, the globe button, and from the browser's
language when none has been chosen. Switch to German and open `/legal/privacy-policy/` or
`/legal/impressum/` to read the live German translation, under a notice that links to the original.
French, English and any other language are served the original with no notice. The terms of use's
German translation is not served, because its version is not published yet, and neither is the
impressum's Spanish one, because Spanish is not a language the demo offers.

To read the page that asks in German, sign in as `returning.user@example.com`, switch to German and
open `/legal/agree/`. The privacy policy's row shows the German summary of what changed, one notice
above the list says the documents are shown in translation and that the original governs, and each
row has a "Read the original" link. Agreeing records German and the words of the notice with the
acceptance. In English or French the page shows the original summary, with no notice.

To see what a person was shown when they agreed on a translated page, sign in as
`disclosure.user@example.com`, open **Everything held about a person** in the admin and ask
about `newcomer.user`. Its privacy policy acceptance reads German, with the German summary and
wording that were live on the day it was given, folded away, and the notice it was shown. The
wording is the one before the German translation was corrected on 14 July 2026, not the
corrected one. The same acceptance appears in that person's own copy of their data: sign in as
`newcomer.user@example.com`, open **Your data** and download the copy.

## Being asked to agree

A signed-in person with something required outstanding is sent from any page to a list of it and
asked to agree, then sent on to where they were going. Open `/legal/agree/` directly to see the
page with no address to return to, which shows it even when only optional documents are
outstanding. Which state you see depends on who you sign in as.

| Sign in as | What you see |
|---|---|
| `one-document.user@example.com` | One required document, agreed to before, with the summary of what changed since. |
| `behind.user@example.com` | One required document, four versions behind, with the summaries of the three since that have one, newest first. |
| `longstanding.user@example.com` | Two required documents, one with a long name. |
| `regular.user@example.com` | Five documents, four required and one optional. |
| `unrecorded.user@example.com` | Two required documents, and the record is never written. |
| `optional.user@example.com` | One document that holds you up and one that is optional. Agree to only the first and you are sent on. |
| `optional-only.user@example.com` | Only an optional document, so the page offers it and lets you continue. |
| `veteran.user@example.com` | Nothing outstanding, so you are sent straight on. |

## A person's own pages

Signed in, a person finds the account area in the user menu. It holds three of the package's
pages:

- **Documents you agreed to**, the list of what they have agreed to.
- **Your data**, where they download a copy of what the demo holds about them. The demo declares
  a profile and the files a person uploaded, so the copy has something in it.
- **Delete account**, where they delete their account and everything the demo holds about them.
  Run `seed_demo` again afterwards to bring the account back, with its acceptances and uploads.

Your data and Delete account ask for the password again before they show anything.
