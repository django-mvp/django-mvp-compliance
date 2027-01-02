# FS-011: Declaring what the project holds about a person

**Serves**: G9 (A person can ask for a copy of their data, or for it to be deleted, from the account area, and the project decides what happens next), G5 (The pages look and behave like the rest of the site without the project writing templates)

The package holds almost nothing about a person, and it never reaches into a project's models on its own. A developer tells it what the project holds by writing one small class for each kind of record, a subclass of `PersonalData` that names a model, the fields to include and whose rows belong to a person, and listing the classes by dotted path in the setting `MVP_COMPLIANCE_PERSONAL_DATA`, in the order they are to appear. Those declared kinds are the one place a project says what it holds about a person: a person's copy of their data is built from them (FS-012), and deleting an account runs each one's deletion (FS-013). The package presents every kind the same way, so the developer writes no template and no style; for data that is not one queryset, or that reads badly in the standard layout, a kind supplies its records with its own code or draws itself with its own template. Each value is labelled by the name the model already gives the field and stored in a form that does not change with the reader's language. A project that sets nothing gets nothing of this: an absent setting and an empty list are told apart. A declaration that cannot work is reported by `manage.py check`, and because the pages built on it ask a person to confirm who they are with django-allauth, the setting makes allauth a requirement that the checks enforce.

## User stories

### US-1 — A developer declares the kinds of record the project holds about a person — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a project that lists dotted paths to `PersonalData` subclasses in `MVP_COMPLIANCE_PERSONAL_DATA`, **When** a person's records are read, **Then** every kind is read, in the order listed.
2. **Given** a kind that names a `model`, its `fields`, and says in `get_queryset(user)` whose rows belong to the person, **When** it is read for one person, **Then** it holds that person's rows and nobody else's, in the queryset's order, with a value for each named field and no other.
3. **Given** a declared field, **When** its value is shown, **Then** it is labelled by the `verbose_name` the model already gives the field, translated into the language the person reads the site in at the moment it is read.
4. **Given** a kind that sets `heading` and `description`, **When** it is read, **Then** its section carries both, as the kind says them.
5. **Given** a kind that names a model but does not override `get_queryset`, **When** it is read, **Then** it raises `NotImplementedError`, because which field points at the person is the project's knowledge and the package never guesses it.
6. **Given** a kind that does not set a key, **When** its section is built, **Then** its key is the class name in lower case; **given** a kind that sets its own `key`, **Then** that key is used.

### US-2 — A developer puts the files a person uploaded into their copy — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a kind whose `fields` name a `FileField`, and a record holding a file, **When** the kind is read, **Then** the value is a `CopiedFile` placed at `files/<key>/<record key>/<field name>/<file name>`, and the file itself goes into the copy.
2. **Given** a record whose file field is empty, **When** the kind is read, **Then** the value is `None`, the record is still there, and the copy is made as normal.
3. **Given** two records, or two file fields of one record, each holding a file of the same name, **When** the copy is made, **Then** both files are in it and neither overwrites the other.
4. **Given** a record whose key would make an unsafe folder name, **When** its file is placed, **Then** the key is made safe and the file stays inside its kind's folder.

### US-3 — A developer declares a kind of which a person has one record — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a kind that sets `single = True`, such as a profile, **When** it is read, **Then** its section carries the flag, and the readable part of the copy shows the record as pairs of label and value.
2. **Given** a kind that leaves `single` at `False`, **When** a person has one record of it, **Then** the readable part still shows it as a table, because a list that happens to hold one record is still a list.

### US-4 — A developer supplies a kind's records with their own code — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a kind that overrides `collect(user)` and returns a `PersonalDataSection` of its own columns and rows, **When** it is read, **Then** that section is used as it is.
2. **Given** such a kind declared beside others, **When** a copy is made, **Then** its records appear in both parts of the copy, in its declared place, like any other kind.

### US-5 — A developer gives a kind its own presentation in the readable part — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a kind that sets `template_name`, **When** a copy is made, **Then** the readable part draws that kind with the template, which receives `section` and `user`, inside the kind's own section.
2. **Given** that kind, **When** the machine-readable part is read, **Then** it carries the kind's records in the same shape as every other kind, whatever the template does.

### US-6 — A developer knows what each declared value becomes — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a field with `choices`, **When** it is read, **Then** the value holds both the stored value and its label: the machine-readable part carries the stored value and the readable part the label.
2. **Given** a relation, **When** it is read, **Then** the machine-readable part carries the related row's key and the readable part its text.
3. **Given** an empty value, `None` or an empty string, **When** it is read, **Then** it is `None`; the readable part shows a dash, marked for screen readers as having no value, rather than leaving the field out.
4. **Given** any other value, **When** it is read, **Then** it is the stored value.
5. **Given** the same records copied once in German and once in English, **When** the two machine-readable parts are compared, **Then** they hold the same data.
6. **Given** a kind that hands back a value JSON cannot hold, **When** a copy is made, **Then** the copy fails as a whole, naming that kind (FS-012), and nothing reports it at start-up.
7. **Given** a kind that overrides `get_value(record, field)` to convert such a value, **When** a copy is made, **Then** the converted value is what both parts carry.

### US-7 — A developer reads the declared kinds in code — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a project that does not set `MVP_COMPLIANCE_PERSONAL_DATA`, **When** `get_personal_data()` is called, **Then** it returns `None`; **given** an empty list, **Then** it returns `[]`, so the two are told apart with `is None`.
2. **Given** a declaration, **When** `get_personal_data()` is called, **Then** it returns an instance of each declared kind, in the order declared.
3. **Given** a project, **When** `personal_data_declared()` is called, **Then** it says whether the setting is present, an empty list included, and imports no kind, so a path that cannot be imported never breaks the project's URLs.
4. **Given** a kind, **When** `kind_path(kind)` is called, **Then** it returns the module and qualified name of its class, the name the package uses for it in errors and logs.

### US-8 — A developer is told at start-up about a declaration that cannot work — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a project that does not set `MVP_COMPLIANCE_PERSONAL_DATA`, or sets it to an empty list, **When** `manage.py check` runs, **Then** nothing about it is reported.
2. **Given** the setting written as a string, or as anything that is not a list or tuple, **When** the checks run, **Then** one error, `mvp_compliance.E005`, says so; a tuple is as good as a list.
3. **Given** an entry that is not a string, a path that cannot be imported, or a class that is not a `PersonalData` subclass, **When** the checks run, **Then** each is its own `mvp_compliance.E006` error naming the path, and it is reported even after the project's URLs have loaded.
4. **Given** two kinds with the same key, or a kind whose key is `agreements`, the key of the package's own section, **When** the checks run, **Then** `mvp_compliance.E006` names both.
5. **Given** a kind with a `model` that lists a field the model does not have, **When** the checks run, **Then** `mvp_compliance.E007` names the kind and the field.

### US-9 — A developer installs django-allauth for the pages that ask a person to confirm who they are — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a project that sets `MVP_COMPLIANCE_PERSONAL_DATA` without `allauth.account` in `INSTALLED_APPS`, **When** the checks run, **Then** `mvp_compliance.E008` says the page needs allauth and how to install it.
2. **Given** a declaration with allauth's `AccountMiddleware` missing from `MIDDLEWARE`, **When** the checks run, **Then** `mvp_compliance.E008` says so.
3. **Given** a project that does not set the setting, **When** the checks run, **Then** allauth is not asked for.
4. **Given** a declaration on a project without `allauth.account`, **When** anyone opens the page for a copy of their data or for deleting their account, **Then** it answers "not found" and reads nothing (FS-012, FS-013).

## Behaviour

### The setting

`MVP_COMPLIANCE_PERSONAL_DATA` is a list (or tuple) of dotted paths, each naming a subclass of `mvp_compliance.personal_data.PersonalData`, in the order the kinds are to appear, in the style of Django's `AUTH_PASSWORD_VALIDATORS`. It is optional and absent by default. While it is absent, nothing built on it exists in the project: no page for a copy (FS-012), no page for deleting an account (FS-013), no menu entry and no check. An empty list is a declaration: it says the project holds nothing about a person beyond what the package holds itself. The package holds none of the project's data and reads no model the project has not named through a kind (Article XIII). A project lists its kinds in one setting it owns, rather than having each app register itself, so the contents and the order are the project's.

### A kind

A kind is a class, shaped like a Django generic view. `model` names the model the rows come from, `fields` the field names to include in order, and `get_queryset(user)` returns the person's rows in the order they are to appear; it has no default and raises `NotImplementedError` until a subclass overrides it. `heading` and `description` say what the kind is called and what it holds, and are read without gathering anything. `key` is the class name in lower case unless the subclass sets one; it names the kind's section and its folder for files, and two kinds cannot share it. `single = True` says a person has one record of the kind, so the readable part shows it as pairs of label and value instead of a table. `template_name` draws the kind in the readable part with the project's template, which receives `section` and `user`. A kind takes a user and never a request and keeps no state between calls, so the same kinds serve a copy made while the person waits and one prepared in the background (issue https://github.com/django-mvp/django-mvp-compliance/issues/116). How a kind says its records are deleted, with `erasure` or its own `erase(user)`, is FS-013.

### Reading a kind

`collect(user)` reads the kind into a `PersonalDataSection`: its `key`, `heading`, `description`, `single` and `template_name`, `columns` as `(name, label)` pairs in the order of `fields`, with each label the field's `verbose_name`, kept lazy so it is translated when it is read, and `rows`, one tuple per record. When a copy collects a section it records the kind's dotted path in the section's `kind`, so a failure later in the copy can name the kind. A kind whose data is not one queryset overrides `collect` and returns a section of its own; a file in its rows is a `CopiedFile`, as the default builds it.

### What a value becomes

`get_value(record, field)` gives, for a field with `choices`, a `Shown` holding the stored value and its label; for a relation, a `Shown` holding the related row's key and its text; for `None` or an empty string, `None`; for a `FileField` with a file, a `CopiedFile`, and `None` when it has none; and otherwise the stored value. The machine-readable part of a copy holds the stored side of a `Shown`, so it is the same in every language and software can match it back to what the project stores; the readable part shows the text. A missing value shows as a dash with the words "No value" for screen readers. The machine-readable part is written with Django's `DjangoJSONEncoder`, so a value it cannot encode (the bytes of a `BinaryField`, a geometry, an object of the project's own) fails the copy as that kind; a kind converts such a value by overriding `get_value`, or before it returns it from `collect`.

### Files

A `FileField` named in `fields` puts its file into the copy. `get_copied_file()` places it at `files/<key>/<record key>/<field name>/<file name>`, with the record's key made safe to use as a folder name, so files of one name in two records or two fields never share a path. A `CopiedFile` holds the path, the file's base name and the stored file, which is opened through the field's own storage only when the copy is written, so files kept on any storage backend work the same.

### Reading the declaration in code

`get_personal_data()` returns an instance of each declared kind in the order declared, `None` while the setting is absent and `[]` when it is empty. `personal_data_declared()` says whether the setting is present, an empty list included, without importing any kind; it is the condition under which the copy page is mounted (FS-012). `kind_path(kind)` returns the dotted path of a kind's class. `deletion_offered()`, which asks whether every kind says how it is deleted, is FS-013's. All four wrap the class methods of `DeclaredPersonalData`, which imports the declared kinds once per process and again when the setting changes, and hands out new instances on each read.

### The checks

`check_personal_data`, registered from `MvpComplianceConfig.ready()`, reports nothing while the setting is absent. Otherwise it reports `mvp_compliance.E005` when the setting is not a list or tuple; `mvp_compliance.E006` for each entry that is not a string, cannot be imported or does not name a `PersonalData` subclass, and for each kind whose key an earlier kind already has or that takes `agreements`, the key of the package's own section; `mvp_compliance.E007` for each field a kind's model lacks; and `mvp_compliance.E008` when `allauth.account` is not installed and again when allauth's `AccountMiddleware` is not listed. The same check reports `mvp_compliance.E009`, about kinds that do and do not say how they are deleted (FS-013).

### django-allauth

The pages built on a declaration ask a person to confirm who they are with django-allauth's reauthentication (FS-012, FS-013), so declaring kinds makes allauth a requirement of this feature and of nothing else in the package. It is installed with the extra `django-mvp-compliance[personal-data]`; the project adds `allauth` and `allauth.account` to `INSTALLED_APPS`, `allauth.account.middleware.AccountMiddleware` to `MIDDLEWARE`, and allauth's URLs. Without `allauth.account` those pages answer "not found", and E008 says what is missing. A confirmation page of the package's own was rejected: it would be a second password form without allauth's rate limits, its second factors, or its record of when a person last confirmed.

## Decisions

Full reasoning, rejected alternatives and history: [decisions.md](decisions.md). Research: [research.md](research.md). The maintainer's planning notes: [planning-notes.md](planning-notes.md).

- **Kinds are listed in a setting, not registered by each app**, so the project decides what is in a person's copy and in what order (ADR 0027).
- **A kind is a class shaped like a generic view**: `model`, `fields` and `get_queryset(user)` for the common case, `collect(user)` for the rest.
- **The declaration is the project reaching its own data through a documented hook it implements**, which is what lets a person's copy hold more than the package's own records; the staff page keeps ADR 0012 (ADR 0027).
- **An absent setting and an empty list differ**: absent, nothing exists; empty, the project says it holds nothing more.
- **Labels come from `verbose_name`; stored values, not their translated labels, go into the machine-readable part.**
- **A kind that is always one record says so** with `single`, rather than any one-row kind being laid out as pairs.
- **A section records the kind that produced it**, so a failure anywhere in the copy names the kind.
- **django-allauth is required, as an optional extra**, and the checks enforce it (ADR 0028).
- **The how-to lives at `docs/how-to/declare-what-the-project-holds-about-a-person.md`.**

## Out of scope

- The "Your data" page, the copy it hands over, and the signal sent for each copy: FS-012.
- How a kind says its records are deleted (`erasure`, `erase`), when deletion is offered, its check `mvp_compliance.E009`, and the page for deleting an account: FS-013.
- What the package holds itself, the acceptances, and how a person's agreements are read: FS-007; producing everything the package holds about a person, for staff: FS-010.
- Preparing a copy in the background, which the declared kinds are shaped to allow: issue https://github.com/django-mvp/django-mvp-compliance/issues/116, a roadmap item with no spec yet.
- Replacing the package's own templates: FS-014.

## Code

- `mvp_compliance/personal_data.py` (`PersonalData`: `heading`, `description`, `model`, `fields`, `single`, `template_name`, `key`, `get_queryset`, `collect`, `get_value`, `get_copied_file`; `PersonalDataSection` with `kind`; `Shown`; `CopiedFile`; `AGREEMENTS`; `get_personal_data`, `personal_data_declared`, `kind_path`)
- `mvp_compliance/checks.py` (`check_personal_data`, `check_account_app`, `import_kind`; ids `mvp_compliance.E005`, `mvp_compliance.E006`, `mvp_compliance.E007`, `mvp_compliance.E008`)
- `mvp_compliance/apps.py` (`MvpComplianceConfig.ready`, which registers the check)
- `mvp_compliance/templates/mvp_compliance/copy/index.html` (pairs for a `single` kind, a table otherwise, a kind's own template), `mvp_compliance/templates/cotton/compliance/copy_value.html` (the `compliance.copy_value` component: a value, a link to its file, or a dash)
- `pyproject.toml` (the extra `personal-data`, `django-allauth>=65.19,<66`)
- Setting: `MVP_COMPLIANCE_PERSONAL_DATA`
- `demo/personal_data.py` (`Profile`, `Uploads`), `demo/settings.py`
- Docs: `docs/how-to/declare-what-the-project-holds-about-a-person.md`, `README.md`, `CONTEXT.md` (**Declared kind**), `CONSTITUTION.md` (Article XIII), `docs/adr/0027-a-persons-copy-of-their-data-is-built-from-kinds-the-project-declares.md`, `docs/adr/0028-a-person-confirms-who-they-are-with-django-allauth-before-a-copy.md`
