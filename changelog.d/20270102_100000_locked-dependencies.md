### Security

- The development lock no longer holds packages with known advisories: Django 6.1.4 (was 6.1.2), sqlparse 0.6.1, docutils 0.23.2, filelock, soupsieve and virtualenv. A project that installs this package resolves its own versions, so nothing changes for it; the demo, the test matrix and contributors' environments now run the fixed releases.

### Fixed

- `nh3` is required at 0.2.14 or later. Earlier releases do not accept the `url_schemes` argument the renderer passes, so a project that resolved below that raised `TypeError` whenever a document version was previewed or published.
