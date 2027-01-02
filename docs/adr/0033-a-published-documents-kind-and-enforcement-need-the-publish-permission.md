# ADR 0033 — A published document's kind, and switching its enforcement off, need the publish permission

**Status:** accepted

## Decision

Once a document has a published version, changing its kind, or switching its enforcement off,
needs `publish_version` as well as `change_document`. In the admin, `DocumentAdmin` shows the two
fields read-only to anyone without it: the kind always, and **Enforced** while it is on.

A document with nothing published stays with `change_document` alone, and so does switching
enforcement on.

## Why

Publishing needs `publish_version` because making a wording binding is a higher level of trust than
writing it. On a published document, the two fields have effects of the same size:

- Making a published privacy policy a notice takes it out of what everybody has outstanding. Nobody
  is asked to agree to it again, and the site-wide agreement check stops nobody over it.
- Clearing **Enforced** on the terms of use lets everyone who has not accepted them past the check.

When the kind was added, `change_document` was judged enough because nothing yet stopped a request
over an outstanding document. The site-wide check
([ADR 0023](0023-enforcement-is-set-on-the-document-and-a-new-document-is-enforced.md),
[ADR 0024](0024-the-site-wide-check-is-a-middleware-and-is-off-until-a-project-lists-it.md)) changed that: without this
rule, a member of staff who may not publish can still decide who is stopped.

Switching enforcement on, and either field on a document nobody can have been asked to agree to yet,
only ever asks more of people, so they need no more than the change permission.

Neither change touches a version or an acceptance, and switching back restores the answer exactly.
The rule is about who decides, not about protecting the record.

## Revisit if

A project needs a role that may change these fields without publishing. That is a permission of its
own, not a reason to drop this one.
