"""Template tags for the package's pages."""

from django import template

from mvp_compliance.models import SiteLanguages

register = template.Library()


@register.simple_tag
def wording_language() -> str:
    """Return the code of the language a version's wording is written in.

    A document is written in the site's main language, whichever language the
    page is drawn in for the visitor, so the wording carries its own ``lang``.

    Returns:
        The site's main language code, to put in a ``lang`` attribute.
    """
    return SiteLanguages.main()
