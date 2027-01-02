# How to declare what your project holds about a person

A person can only be given a copy of their data if the package knows where your project keeps
it. You tell it by writing one small class for each kind of record your project holds about a
person, such as their profile or the files they uploaded, and listing the classes in a
setting. The package holds none of this data itself and reads nothing from your models that
you have not named. Once you have declared your kinds, the account area gains a page,
**Your data**, where a signed-in person downloads a copy ([what it holds](#what-a-person-gets)).

## Before you start

The page that hands a person their data asks them to confirm who they are first, using
[django-allauth](https://docs.allauth.org/)'s reauthentication. That makes django-allauth a
requirement of this feature, and of nothing else in the package. Install it with the extra:

```bash
pip install "django-mvp-compliance[personal-data] @ git+https://github.com/django-mvp/django-mvp-compliance.git"
```

Then set allauth's account app up in your project:

```python
# settings.py
INSTALLED_APPS = [
    # ...
    "allauth",
    "allauth.account",
    "mvp_compliance",
]

MIDDLEWARE = [
    # ...
    "allauth.account.middleware.AccountMiddleware",
]
```

```python
# urls.py
urlpatterns = [
    # ...
    path("accounts/", include("allauth.urls")),
]
```

## Steps

1. Write a kind for each sort of record. Subclass `PersonalData`, name the model and the
   fields to include, and say whose rows belong to the person in `get_queryset`:

   ```python
   # datasets/personal_data.py
   from django.utils.translation import gettext_lazy as _

   from mvp_compliance.personal_data import PersonalData

   from datasets.models import Dataset


   class Datasets(PersonalData):
       heading = _("Datasets you uploaded")
       description = _("Every dataset you uploaded, with its file.")
       model = Dataset
       fields = ["title", "licence", "created", "upload"]

       def get_queryset(self, user):
           return Dataset.objects.filter(owner=user)
   ```

   `get_queryset` has no default. Which field points at the person is something only your
   project knows, so a kind that does not override it raises `NotImplementedError`.

2. List the kinds by dotted path, in the order you want them shown:

   ```python
   # settings.py
   MVP_COMPLIANCE_PERSONAL_DATA = [
       "accounts.personal_data.Profile",
       "datasets.personal_data.Datasets",
   ]
   ```

3. Mount the package's pages, and django-mvp's account area beside them, if you have not
   already:

   ```python
   # urls.py
   urlpatterns = [
       # ...
       path("legal/", include("mvp_compliance.urls")),
   ]
   ```

   The page is then at `legal/data/` (the name `mvp_compliance:personal-data`), and the
   account area's menu has an entry for it, **Your data**.

4. Run `python manage.py check`. A path that cannot be imported, a field the model does not
   have and a missing allauth setup are each reported, with the id of the check that found
   them (see [The checks](#the-checks)).

The setting is optional. While it is absent, nothing of this feature exists in your project:
the page's address does not resolve and the menu has no entry. An empty list counts as a
declaration: it declares that your project holds no personal data of its own, and the person's
copy then holds only the documents they agreed to. The page also answers "not found" in a
project that mounts no account area.

## What a person gets

A signed-in person opens **Your data** and is first sent to allauth's own confirmation page
to confirm who they are, then returned to the page. A person whose account has no password
and no second factor is not asked, because allauth treats that account as already confirmed.

The page says what the download is and has a **Download a copy** button. It does not list the
kinds you declared. Opening it reads none of your data. Pressing the button builds one `.zip` file, named
`copy-of-your-data-<date>.zip`, holding only the kinds the person has at least one record of. A kind they have none of is left
out of both the page and the data, and so are the documents they agreed to when they have agreed
to none. The copy holds:

- `index.html`, a page that opens in any browser with no network. It has a contents list, a
  section for each kind the person has records of, in the order you declared them (a kind with `single = True` as pairs of
  label and value, any other as a table), and the package's own section, the documents the
  person agreed to, last. Each acceptance shows the document, version and time, with the
  wording as it stood at publication folded away. An acceptance given on a translated page
  also shows the language, the translated summary, the translated wording folded away and the
  notice. A missing value shows as a dash.
- `data.json`, the same records for use in other software: `made_at`, `person` and a list of
  sections, each with its `key`, `heading`, `fields` (name to label) and `records`. Every record
  is keyed by field name, and a file's value is its path inside the zip.
- `files/<key>/<pk>/<field>/<name>`, each file your kinds put into the copy, with its bytes.

The page is `mvp_compliance.views.PersonalDataView`, and `PersonalDataCopy` in
`mvp_compliance.personal_data` builds the zip from the sections the kinds return. The
package's own section is `AgreementsPersonalData`, a kind with the key `agreements` that the
package adds after yours whenever the person has agreed to something. You never declare it.

Nothing is stored. The copy is built for the request, sent, and gone. The page and the
download are marked `no-store`, so no browser or shared cache keeps either, and the page checks
the CSRF token itself, so a request replayed after allauth's confirmation page is checked even
in a project that does not run `CsrfViewMiddleware`.

The package puts no limit on how often a person asks, and each request builds a full copy. A
project that needs a limit can wrap `PersonalDataView` in its own URL configuration or add
throttling middleware for its path.

Each kind's rows are read once, and a foreign key a kind lists is fetched with the row unless
your `get_queryset` already sets `select_related`, so a copy costs the same number of queries
whatever the number of records.

A copy that cannot be completed is never handed over in part. If any kind fails, whether its
`collect` raises, a file cannot be opened or its own template fails to draw, the person gets
the page again with an error alert and the status 500, and the log has an error naming the
failing kind's dotted path, with the original exception attached. The error is a
`PersonalDataError`, raised from the original, whose `kind` is that path. Everything a kind
returns is checked inside that guard: a section of the wrong type, a row that is not as long as
the columns, a value whose `str()` raises, a kind that cannot be created. Anything else that goes
wrong while the copy is built, such as django-mvp's stylesheet being missing, ends in the same
alert, the half-made file is closed and the log names "the copy". The alert says the site has
been told and to contact the site if it keeps happening.

A site with `USE_TZ = False` works: a naive datetime is shown as it is, and the file name takes
the date it was made on.

The page's lead says what it is: a copy of the records the site lists about the person, and the
page names the files only on a site that declares a kind with a file field. The copy's own
section for the documents a person agreed to adds a column, "Address you agreed from", when any
of them holds an address, and says so in its description.

It adds four more columns when any acceptance was given on a page shown in a translation, and
says so in its description: the language the person was shown (`language`, the code `de` in
`data.json` and the language's name on the page), the translated wording (`translated_wording`)
and summary (`translated_summary`) that were live at the moment they agreed, and the notice
they were shown (`translation_notice`). The wording is found from the translation's history, so
a correction made after they agreed is never shown as what they read. Each is empty for an
acceptance given on the original, and a site with no acceptance given on a translation has none
of the four columns, and the description it had before.

## What a value becomes

Each name in `fields` becomes a column, labelled with the model field's `verbose_name`, which
stays lazy so it is translated when it is read. The value in each row is:

- a `Shown`, for a field with `choices`: its stored value and its label,
- a `Shown`, for a relation: the related row's key and its `str()`,
- `None`, for an empty value (`None` or an empty string),
- a `CopiedFile`, for a `FileField` that has a file, and `None` when it has none,
- the stored value, for anything else.

`data.json` holds the stored side of a `Shown`, so the data is the same whatever language the
person reads the site in, and software can match a value back to what the project stores. The
readable page shows the label. A kind that overrides `collect` can return a `Shown` of its own for
any value that is stored one way and read another.

A `CopiedFile` holds the file's `name`, the stored `field_file` and the `path` it takes
inside a copy: `files/<key>/<pk>/<field>/<name>`. The primary key and the field's name are in
the path, so two records, or two file fields of one record, that each hold a file called
`report.pdf` do not collide. A primary key is made safe to use as a folder name first. The `key` is the class name in
lower case, so `Datasets` has the key `datasets`. Set `key` on the class to choose another. Two
kinds cannot share a key.

## Values that JSON cannot hold

`data.json` is written with Django's `DjangoJSONEncoder`, so every value a kind hands back must
be one it can encode: text, numbers, booleans and `None`; lists and dicts, which covers
`JSONField` and `ArrayField`; dates, datetimes and timedeltas; and `Decimal`, `UUID` and lazily
translated text. Anything else, such as the bytes of a `BinaryField`, a GIS geometry, a
timezone-aware `time` or an object of your own, cannot be written.

A value that cannot be written fails the copy as a whole, as any other failure does: the person
gets no download, and the error is logged naming the kind. Nothing tells you at start-up, so
convert such a value yourself by overriding `get_value`:

```python
import base64


class Signatures(PersonalData):
    model = Signature
    fields = ["signed_at", "image", "location"]

    def get_queryset(self, user):
        return Signature.objects.filter(signer=user)

    def get_value(self, record, field):
        if field.name == "image":
            return base64.b64encode(record.image).decode()
        if field.name == "location":
            return record.location.geojson
        return super().get_value(record, field)
```

A kind that overrides `collect` converts its values the same way before it returns them.

## A person who has one record

Set `single = True` when a person has one record of a kind, not a list. The profile is the
usual case:

```python
class Profile(PersonalData):
    heading = _("Your profile")
    description = _("The details on your account.")
    model = get_user_model()
    fields = ["username", "email", "date_joined"]
    single = True

    def get_queryset(self, user):
        return get_user_model().objects.filter(pk=user.pk)
```

The section carries the flag so that whatever draws it can show the record's fields as pairs
rather than a table.

## Data that is not one queryset

Override `collect` when what you hold about a person does not fit one model and one queryset.
It receives the user and returns a `PersonalDataSection`:

```python
from mvp_compliance.personal_data import PersonalData, PersonalDataSection


class Messages(PersonalData):
    heading = _("Messages")
    description = _("How many messages you sent.")

    def collect(self, user):
        sent = Message.objects.filter(sender=user).count()
        return PersonalDataSection(
            key=self.key,
            heading=self.heading,
            description=self.description,
            columns=(("sent", _("Messages sent")),),
            rows=((sent,),),
        )
```

`columns` is a tuple of `(name, label)` pairs and each row is a tuple of values in that order.
A file in a row is a `CopiedFile`, built the same way the default builds it.

## A kind drawn your own way

Set `template_name` to a template of your own to have a kind drawn by it in the readable page
of a copy, `index.html`, instead of the standard table or pairs. The template receives
`section`, the kind's `PersonalDataSection`, and `user`, and its output is placed inside the
kind's section. A kind with no rows is not drawn with it. `data.json` keeps the standard shape
whatever the template does, so the two always hold the same records.

The readable page itself, `mvp_compliance/copy/index.html`, is not offered for replacement. A
kind's own `template_name` is the way to change how the copy draws it.

## Hearing about each copy

The package keeps no record that a copy was made. If your site needs one, connect a receiver to
`mvp_compliance.signals.personal_data_copied`. It is sent once for each copy handed over, when the
download starts, and never for a copy that could not be made:

```python
from django.dispatch import receiver
from mvp_compliance.signals import personal_data_copied


@receiver(personal_data_copied)
def note_copy(sender, user, kinds, **kwargs):
    CopyRequest.objects.create(user=user, kinds=kinds)
```

`user` is the person the copy is about. `kinds` is the key of each kind of record in the copy,
in order: only the kinds the person has records of, with `"agreements"` last when they have
agreed to something. A receiver that raises is logged and does not stop the
person getting their copy. Whatever your receiver keeps about the person is your project's own
record, kept under your project's rules.

## Letting a person delete their account

Each kind can also say how its records are deleted, with `erasure` or `erase()`. See [How to
say how your project deletes what it holds about a person](delete-an-account.md).

## Reading the declared kinds in code

`get_personal_data()` returns an instance of each declared kind, in the order declared. It
returns `None` while the setting is absent and `[]` when it is an empty list, so test the
result with `is None`, never for truthiness:

```python
from mvp_compliance.personal_data import get_personal_data

kinds = get_personal_data()
if kinds is not None:
    sections = [kind.collect(user) for kind in kinds]
```

`personal_data_declared()` says whether the setting is present, an empty list included,
without importing any kind. It is the condition under which the **Your data** page is mounted
and its menu entry offered:

```python
from mvp_compliance.personal_data import personal_data_declared

if personal_data_declared():
    ...
```

All of these read the setting through `DeclaredPersonalData`, whose class methods `kinds()`,
`declared()`, `path()` and `deletion_offered()` they wrap. It imports the declared kinds the
first time they are asked for and keeps the classes for the life of the process, so the account
menu asking on every request imports nothing again. Each call still hands out new instances. It
forgets them when the setting changes, `override_settings` in a test included. A kind that fails
to import is not kept: `deletion_offered()` logs the failure once and answers `False`.

## The checks

`manage.py check` reports a declaration that cannot work:

| Id | Reported when |
|---|---|
| `mvp_compliance.E005` | The setting is a string or anything that is not a list or tuple. |
| `mvp_compliance.E006` | A path cannot be imported or its kind created without arguments, does not name a `PersonalData` subclass, or gives a key an earlier kind already has, or `agreements`, the key of the package's own section. One error for each, naming the path. |
| `mvp_compliance.E007` | A kind with a `model` lists a field in `fields` that the model does not have, or one that is not a column of the model's own table: a many-to-many, a reverse relation or a generic relation has no single value to write, and every copy for a person who has a related row would fail. |
| `mvp_compliance.E008` | `allauth.account` is not installed, or its `AccountMiddleware` is not in `MIDDLEWARE`. |
| `mvp_compliance.E009` | One kind says how its records are deleted and another does not, or an `erasure` is neither constant. One error for each, naming the path. Also `erasure = PersonalData.DELETE` on a kind that does not override `get_queryset()`: it has no rows to delete and every deletion would be refused. See [How to say how your project deletes what it holds about a person](delete-an-account.md). |
| `mvp_compliance.E012` | `allauth.account` is installed and its addresses are not mounted, so `account_reauthenticate` does not reverse and the page that asks a person to confirm who they are fails. Add `path("accounts/", include("allauth.urls"))` to the URLconf. |
| `mvp_compliance.E013` | A kind that does not override `collect()` has not said whose rows are whose: it does not override `get_queryset()`, so every copy fails. |
| `mvp_compliance.W003` | A kind with `erasure = PersonalData.WITH_ACCOUNT` has a `model` with no foreign key to the user model that cascades on delete. Its rows would stay after the account goes, though the delete page lists them as deleted. Delete them in `erase()` instead. |
| `mvp_compliance.E014` | A kind's `key` is not a slug. It becomes a folder inside the zip and an HTML id, so a `/` or `..` in it is refused. |

Nothing is reported while the setting is absent.
