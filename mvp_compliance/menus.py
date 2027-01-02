"""The package's entries in the account area's menu, under a heading of their own.

An entry whose address does not resolve is dropped by the menu, so a project
that does not mount the package's pages gets no entry and no failure. A heading
left with no entries under it is not drawn.

"Your data" and "Delete account" lead to pages that ``urls.py`` mounts only
under a condition. Each carries that condition as its check, so the menu never
tries, and logs a failure to reach, a page the project has not mounted.
"""

from django.utils.translation import gettext_lazy as _
from flex_menu import MenuItem
from mvp.menus import AccountCenterMenu, MenuGroup

from mvp_compliance.personal_data import deletion_offered, personal_data_declared

AccountCenterMenu.append(
    MenuGroup(
        name="privacy",
        extra_context={"label": _("Privacy")},
        children=[
            MenuItem(
                name="agreed-documents",
                view_name="mvp_compliance:agreed",
                extra_context={
                    "label": _("Documents you agreed to"),
                    "icon": "document",
                },
            ),
            MenuItem(
                name="personal-data",
                view_name="mvp_compliance:personal-data",
                extra_context={"label": _("Your data"), "icon": "download"},
                check=lambda request, **kwargs: personal_data_declared(),
            ),
            MenuItem(
                name="delete-account",
                view_name="mvp_compliance:delete-account",
                extra_context={"label": _("Delete account"), "icon": "delete"},
                check=lambda request, **kwargs: deletion_offered(),
            ),
        ],
    )
)
