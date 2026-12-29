### Changed

- A published version's standing is now guarded as well as its wording. `Version.objects.update()` refuses `status`, and `save()` moves it only the three ways locking, returning to a draft and publishing do. Making an earlier version current again, or superseding the version in force with nothing to replace it, raises `PublishedVersionError`. `bulk_create(update_conflicts=True)` of a held field is refused whatever the new rows' keys, for versions and translations, and an upsert of an acceptance is refused.
- `Acceptance.objects.create()`, saving a new `Acceptance` and `bulk_create()` now refuse an acceptance of a draft or a pending version, and a `subject` that is not the primary key of the `user`, with `RecordError`, as `record()` already did. A new row with no `subject` takes its user's. `AcceptanceFactory` in a project's own tests that relied on a draft now needs a published version.
- `Acceptance.objects.record_many()` returns the person's acceptances of those versions as the database holds them afterwards, so a caller can tell a version that was not recorded.
- A version is numbered by the year in the site's time zone, whichever time zone is active for the person publishing.
- `manage.py check` now also reports an exempt address of `/` or without a leading slash, an interval of infinity, `nan` or a negative number, `MVP_COMPLIANCE_AGREEMENT_EXEMPT_URLS` or `MVP_COMPLIANCE_AGREEMENT_EXEMPT_USERS` set to anything but a list or tuple, `MVP_COMPLIANCE_DOCUMENTS` that is not a mapping, a redirect name that does not reverse, allauth's addresses not mounted, a personal-data kind that lists a many-to-many or reverse relation, never says whose rows are whose, has a key that is not a slug, cannot be created, deletes with the account over a model that does not cascade from it, or sets `erasure = DELETE` with no `get_queryset()`. Ids `mvp_compliance.E010` to `E014` and `W001` to `W003` are new. `E003` and `E004` report more values and keep their meaning.

### Fixed

- The agreement check no longer stops a person from reaching allauth's page that confirms who they are, so a person who will not agree to new terms can still take their data or delete their account.
- Writing the agreement check's finding to the session no longer extends the session's expiry, the finding is kept for the person it was made for only, and the answers that send a person to the page that asks are never cached.
- When the page that asks has no address, the agreement check now logs one warning for the process.
- `Version.objects.bulk_create(update_conflicts=True)` can no longer rewrite a published version, `Version.delete()` asks the stored row rather than the instance, and `Translation.publish()` refuses wording that was changed on the instance and not saved.
- `Document.objects.update(slug=...)` runs the slug rules the form runs.
- Two people publishing one document at the same moment on SQLite now get a message to try again, not a server error.
- Asking what a visitor who is not signed in has outstanding returns an empty answer, not an error about recording. An address that is not an IP address, such as a scoped IPv6 address, is no longer stored as the address an acceptance came from.
- The primary keys follow `BigAutoField` whatever the project's `DEFAULT_AUTO_FIELD` is, so `makemigrations` no longer proposes a migration that alters every key.
