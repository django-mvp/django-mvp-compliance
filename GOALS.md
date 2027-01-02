# Goals

These are the standing directions `django-mvp-compliance` works toward. Each one is a capability or
quality to steer by, not a task that gets ticked off. Whether any goal has been served well enough
is decided in the roadmap, the feature specs, and review, never by the goal itself.

This file carries no version numbers or release plan; that lives in the roadmap. For what the
package is, what it stays out of, and the principles that settle a close call, read the
*Scope & philosophy* section of the [README](README.md).

Importance is a tag on each goal, not a ranking:

- **Essential** — not worth adopting without it.
- **Expected** — a complete, dependable version is expected to have it.
- **Aspirational** — a genuine want whose absence never makes the package incomplete.

| ID | Goal | Importance | Status | Notes |
|----|------|------------|--------|-------|
| G1 | A legal document is reworded and published without touching the repository or waiting for a deploy | Essential | Served | Written, previewed and published in the admin. |
| G2 | What a person agreed to can be produced later, exactly as they saw it | Essential | Served | The stored HTML and the answer about a person. |
| G3 | A user who has not accepted the current version is asked to before they continue | Essential | Served | The page that asks and the middleware. |
| G4 | Documents can be published in more than one language | Expected | Partly | Translations are written and put live; showing a reader their language is planned. |
| G5 | The pages look and behave like the rest of the site without the project writing templates | Essential | Served | They render in the django-mvp shell. |
| G6 | The documents a site actually needs are handled the same way: privacy policy, terms, user agreements, cookie policy | Expected | Served | Any document, and notices. |
| G7 | Visitors can give, refuse and later change cookie consent, and the site honours it | Expected | Planned | No cookie code exists yet. |
| G8 | A signed-in person can see what they have agreed to and what they chose | Expected | Partly | What they agreed to is served; cookie choices are planned. |
| G9 | A person can ask for a copy of their data, or for it to be deleted, from the account area, and the project decides what happens next | Aspirational | Served | The copy and the delete page, for the kinds a project declares. |

_Written 2026-09-21. Revise as the goals change._
