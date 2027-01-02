# Settings and system checks

Every setting is read when it is used, so a change takes effect without a restart in a test or a
shell. Each is a plain name in `settings.py`. A value that cannot work is reported by
`manage.py check`, which also runs on `runserver` and `migrate`.

## Settings

| Setting | Default | What it does | Read more |
|---|---|---|---|
| `MVP_COMPLIANCE_AGREEMENT_CHECK_INTERVAL` | `60` | Seconds a signed-in person found to have nothing enforced outstanding is left alone. `0` asks on every request. A finite, non-negative number. | [Enforcement](../enforcement.md#the-delay) |
| `MVP_COMPLIANCE_AGREEMENT_EXEMPT_URLS` | `[]` | Paths, each starting with a slash, that stay reachable for a person who has not agreed. A list or tuple. | [Enforcement](../enforcement.md#keeping-your-own-addresses-reachable) |
| `MVP_COMPLIANCE_AGREEMENT_EXEMPT_USERS` | `[]` | Sign-in values of accounts the check never stops, compared case-sensitively. Use it for machine accounts only. A list or tuple. | [Enforcement](../enforcement.md#letting-accounts-past) |
| `MVP_COMPLIANCE_AGREEMENT_REDIRECT_URL` | `"/"` | Where a person is sent once they have agreed, when the address they came from is missing or not on the site. A path, an address or the name of a URL pattern. | [Pages](../pages.md#sending-a-person-to-the-page) |
| `MVP_COMPLIANCE_PERSONAL_DATA` | unset | The kinds of record the project holds about a person, as dotted paths. Setting it, an empty list included, mounts the "Your data" page, and saying how each kind is deleted mounts the delete pages. | [Declare what the project holds](../how-to/declare-what-the-project-holds-about-a-person.md) |
| `MVP_COMPLIANCE_RENDERER` | unset | A dotted path to a subclass of `MarkdownRenderer`, to change the tags a version may use. | [Data model](../models.md#rendering) |
| `MVP_COMPLIANCE_ACCEPTANCES_SURVIVE_ACCOUNT_REMOVAL` | `True` | Whether acceptances stay when the account they name is removed. | [Data model](../models.md) |
| `MVP_COMPLIANCE_DOCUMENTS` | `{}` | The documents the project links to, as a mapping of slug to name. They are created when `migrate` runs. | [Data model](../models.md#declaring-documents) |
| `MVP_COMPLIANCE_RECORD_IP_ADDRESS` | `False` | Whether an acceptance keeps the address it was made from. Only `REMOTE_ADDR` is read. | [Data model](../models.md#optional-evidence) |

## System checks

| Id | Reported when |
|---|---|
| `mvp_compliance.E001` | The agreement check is listed and the page that asks has no address. |
| `mvp_compliance.E002` | Nothing that identifies the signed-in user comes before the agreement check. |
| `mvp_compliance.E003` | `MVP_COMPLIANCE_AGREEMENT_EXEMPT_URLS` or `MVP_COMPLIANCE_AGREEMENT_EXEMPT_USERS` is not a list or tuple. |
| `mvp_compliance.E004` | `MVP_COMPLIANCE_AGREEMENT_CHECK_INTERVAL` is not a finite, non-negative number. |
| `mvp_compliance.E005` | `MVP_COMPLIANCE_PERSONAL_DATA` is not a list or tuple. |
| `mvp_compliance.E006` | A declared path cannot be imported or created, does not name a `PersonalData` subclass, or gives a key an earlier kind has. |
| `mvp_compliance.E007` | A kind lists a field its model lacks, or one that is not a column of its own table. |
| `mvp_compliance.E008` | `allauth.account` is not installed, or its middleware is not listed. |
| `mvp_compliance.E009` | A kind's way of being deleted is missing, is neither constant, or is `DELETE` with no `get_queryset()`. |
| `mvp_compliance.E010` | `MVP_COMPLIANCE_DOCUMENTS` is not a mapping. |
| `mvp_compliance.E011` | `MVP_COMPLIANCE_AGREEMENT_REDIRECT_URL` is a name that does not reverse. |
| `mvp_compliance.E012` | allauth is installed and its addresses are not mounted. |
| `mvp_compliance.E013` | A kind does not say whose rows are whose. |
| `mvp_compliance.E014` | A kind's key is not a slug. |
| `mvp_compliance.W001` | An exempt address of `/` covers every address. |
| `mvp_compliance.W002` | An exempt address without a leading slash covers none. |
| `mvp_compliance.W003` | A kind deleted with the account has a model that does not cascade from it. |

The agreement checks are explained under [Enforcement](../enforcement.md#the-system-checks) and the
personal-data checks in [Declare what the project holds](../how-to/declare-what-the-project-holds-about-a-person.md#the-checks).
A check can be silenced by id in `SILENCED_SYSTEM_CHECKS`, so an id keeps its meaning.
