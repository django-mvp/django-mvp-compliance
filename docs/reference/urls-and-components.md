# URLs, menu entries and components

The addresses `mvp_compliance.urls` mounts, the entries the package adds to django-mvp's Account
Center, and the components its pages are built from. To mount the URLs, see
[how to install and set up the package](../developer/install-and-set-up.md).

## URLs

Include `mvp_compliance.urls` once. Every name is in the `mvp_compliance` application namespace,
so a link is `{% url 'mvp_compliance:document' 'privacy-policy' %}`.

| Name | Path | Who can open it | Shows |
|---|---|---|---|
| `agree` | `agree/` | A signed-in person | The page that asks a person to agree to what is outstanding. See [Pages](../pages.md) |
| `agreed` | `agreed/` | A signed-in person | The documents the person agreed to, and the versions |
| `personal-data` | `data/` | A signed-in person | The page to download a copy of their data. Mounted only while `MVP_COMPLIANCE_PERSONAL_DATA` is set, an empty list included |
| `delete-account` | `delete/` | A signed-in person | The page to delete their account. Mounted only while every declared kind says how it is deleted |
| `account-deleted` | `deleted/` | Anyone | The page shown after the account is deleted. Mounted with `delete-account` |
| `comparison` | `<slug>/compare/` | Anyone | Two published versions of a document compared. The query string `?from=<number>&to=<number>` names them |
| `document` | `<slug>/` | Anyone | A document's version in force. `?version=<number>` asks for an earlier one, and `?original=1` asks for the version's own wording when a translation would be shown |

The fixed paths come before the slug route, so no document answers at `agree/`, `agreed/`, `data/`,
`delete/` or `deleted/`. The settings that condition the last three are in the
[settings reference](settings.md).

## The Account Center

The package adds a **Privacy** group to django-mvp's Account Center menu. An entry whose page the
project has not mounted is left out, and a group with no entries is not drawn.

| Entry | Leads to | Shown |
|---|---|---|
| Documents you agreed to | `mvp_compliance:agreed` | Always |
| Your data | `mvp_compliance:personal-data` | While the project declares what it holds |
| Delete account | `mvp_compliance:delete-account` | While every declared kind says how it is deleted |

## Components

Each is a django-cotton component in the `compliance` namespace. The package's own pages use
them, and a project page of its own can place them.

`<c-compliance.documents :documents="documents" :current="document" />`
: The side panel that lists every readable document, with the open one marked as the current page.
  Used by the document page and the comparison page.

`<c-compliance.outstanding ... />`
: One outstanding document as a row on the page that asks: its name, whether it is required, its
  version in force, what changed since the person last agreed, and the toggle that agrees to it.
  Its props are described under [Asking a person to agree](../pages.md#asking-a-person-to-agree).

`<c-compliance.translation_notice :notice="notice" :original="original" />`
: The notice that a text is a translation, or that it is the original, with a link to the other
  when `original` is given. See
  [how to offer a document in your readers' languages](../developer/offer-a-document-in-your-readers-languages.md).

`<c-compliance.copy_value :value="value" />`
: One value in a copy of a person's data: a link to its file, the text, or an em dash when there is
  none.

## Template tag

Load `mvp_compliance` to use it.

`{% wording_language %}`
: Prints the code of the language a version's wording is written in, which is the site's
  `LANGUAGE_CODE`. Use it as the `lang` of an element that holds a version's wording.
