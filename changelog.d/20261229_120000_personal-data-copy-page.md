### Security

- The page that makes a copy of a person's data now checks the CSRF token itself, as the agreement and account deletion pages already did, so a request allauth replays after its confirmation page is checked even in a project that does not run `CsrfViewMiddleware`.
- The copy page, its download and the account deletion page are marked `no-store`, so no browser or shared cache keeps them.

### Fixed

- A copy of a person's data runs the same number of queries however many records a kind lists, reads each kind's rows from the database as a stream, and encodes `data.json` once instead of twice.
