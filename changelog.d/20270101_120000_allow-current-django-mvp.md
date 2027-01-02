### Changed

- The package installs next to any django-mvp release from 0.51.0 on. The upper limit on django-mvp is gone, so django-mvp 0.53 and 0.54 no longer force an older release or a failed install.

### Fixed

- The lead line under the title of the agree page, the agreed documents page, the personal data page and the delete account page shows again with django-mvp 0.54. The page title component there skips a lead given as an attribute when it is a translated string, so these pages now give it as a slot.
