# FS-012 planning notes

Built from:

- https://github.com/django-mvp/django-mvp-compliance/blob/6696e6a78cdbfe7563fb178564736b1ba3634d83/specs/012-copy-of-own-data/planning-notes.md (the opening line and N1, which FS-011 also carries; N3. N2 is in FS-011 and FS-013)

N1 and N3 are the numbers the notes had in 012 (a person downloads a copy of their data), the old specification they come from, and [research.md](research.md) says what was done with each. The maintainer's words are kept exactly as he wrote them; where the text around them named him, it says "the maintainer". Issue numbers are this repository's: #116 is the open issue on preparing a copy in the background.

## About these notes

From 012.

Suggestions from the maintainer for research and planning. Each is answered by name in `research.md`.

## Kinds declared in a setting, and one consistent copy

From 012.

### N1 — Flexible for host projects, consistent for people

> This is a fairly important feature to get right so I suggest thinking carefully about what is
> required and how we can maintain flexibility while also providing a consistent UI and UX.

The direction agreed with the maintainer before the spec was written: each app describes what it holds about a
person, and the package presents it. A project lists its kinds in a setting, in the style of
`AUTH_PASSWORD_VALIDATORS`, each a dotted path to a class shaped like Django's generic views:

```python
MVP_COMPLIANCE_PERSONAL_DATA = [
    "accounts.personal_data.Profile",
    "datasets.personal_data.Datasets",
]


class Datasets(PersonalData):
    heading = _("Datasets you uploaded")
    model = Dataset
    fields = ["title", "licence", "created"]  # labels from verbose_name
    file_fields = ["upload"]  # copied into files/

    def get_queryset(self, user):
        return Dataset.objects.filter(owner=user)
```

Overriding `collect(user)` covers data that is not one queryset (US-2), and a `template_name`
gives a kind its own presentation in the readable part. The copy is one zip: `index.html`
readable offline, `data.json`, and `files/`. The person's identity is confirmed before the copy is
made, using allauth's reauthentication where the project has it, which mvp-accounts already wires
up. A signal fires after each copy, in the style of `version_published`.

## Built on the spot now, in the background later

From 012.

### N3 — Built on the spot now, in the background later

> The on-the-spot vs email question is something only the host project can answer. It should
> probably become a setting. We should also provide a way to turn this into a background task so
> that a server doesn't get overwhelmed for large processing requests.

That is #116. Here the copy is built in the request. The declared kinds take a user and never a
request, so #116 can run the same kinds in a background task with no change to a project's code.
