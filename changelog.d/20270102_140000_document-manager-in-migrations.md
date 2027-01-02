### Fixed

- A data migration's `Document.objects.update()` now refuses a slug the admin form would refuse (upper case, underscores, doubled hyphens, a reserved address), as it already does outside migrations. `DocumentManager` is now carried into migrations, as the managers for versions, translations and acceptances are, with a migration that records it.
