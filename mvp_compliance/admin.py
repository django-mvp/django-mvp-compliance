"""The admin pages for writing, previewing and publishing documents, and for disclosure."""

from collections.abc import Callable
from datetime import datetime
from typing import TYPE_CHECKING, Any, cast

from django.contrib import admin, messages
from django.contrib.admin.utils import unquote
from django.core.exceptions import PermissionDenied
from django.db.models import Count, F, Prefetch, Q
from django.http import Http404, HttpRequest, HttpResponse, HttpResponseRedirect
from django.template.response import TemplateResponse
from django.urls import path, reverse
from django.utils.html import format_html, format_html_join
from django.utils.safestring import mark_safe
from django.utils.translation import gettext_lazy as _

from mvp_compliance.conf import declared_documents
from mvp_compliance.exceptions import PublishError
from mvp_compliance.forms import DisclosureForm, TranslationForm, VersionForm
from mvp_compliance.models import (
    Disclosure,
    Document,
    Translation,
    TranslationQuerySet,
    Version,
    language_name,
    main_language,
    offered_languages,
)
from mvp_compliance.records import produce, resolve_subject
from mvp_compliance.rendering import render_markdown


def kept_language_note(code: str) -> str:
    """Say why a translation in ``code`` is kept but no longer offered (FS-003 US-16).

    Args:
        code: The language of a translation the site no longer offers.

    Returns:
        That the language became the site's main one, or that the site no
        longer offers it.
    """
    if code == main_language():
        return str(_("This is now the site's main language."))
    return str(_("The site no longer offers this language."))


class MissingTranslationFilter(admin.SimpleListFilter):
    """Narrow versions to those with no current translation in a language.

    Offered only while the site offers a language, since until then nothing
    about translations appears.
    """

    title = _("Missing a translation")
    parameter_name = "missing_translation"

    def lookups(self, request: HttpRequest, model_admin: admin.ModelAdmin) -> list:
        """Offer any offered language, and one choice for a gap in any of them.

        Args:
            request: The current request.
            model_admin: The version admin.

        Returns:
            The choices, empty (hiding the filter) when no language is offered.
        """
        languages = offered_languages()
        if not languages:
            return []
        return [("any", _("Any language")), *languages]

    def queryset(self, request: HttpRequest, queryset: Any):
        """Keep the versions lacking a translation in the chosen language.

        Args:
            request: The current request.
            queryset: The versions the list would show.

        Returns:
            The narrowed queryset, or the original when no choice is made.
        """
        choice = self.value()
        if choice == "any":
            return queryset.missing_translation()
        if choice in dict(offered_languages()):
            return queryset.missing_translation(choice)
        return queryset


class RowPagesMixin:
    """The pages the version and translation admins serve for one row.

    A page that shows the row, a preview of what a reader is served, and a
    confirmation page for each act that cannot be taken back: all of them do
    the same things in the same order, so they are written once.

    Attributes:
        preview_template: The template of the preview page.
    """

    preview_template = ""

    if TYPE_CHECKING:
        # Supplied by the ModelAdmin this is mixed into.
        admin_site: admin.AdminSite
        opts: Any
        get_object: Callable[..., Any]
        has_view_permission: Callable[..., bool]

    def holds_stored_html(self, row: Any) -> bool:
        """Say whether the row's stored ``html`` is what a reader is served."""
        raise NotImplementedError

    def output_for(self, row: Any):
        """Return the HTML a reader would be served for this row.

        The stored ``html`` of a row that has been put live is the evidence of
        what somebody was shown, so it is read rather than produced again: a
        fresh rendering can differ after a library upgrade or a change to the
        allow list (Article XII). Anything else is rendered here, as
        publication will.

        Args:
            row: The version or wording to show.

        Returns:
            The stored HTML, or a fresh rendering.
        """
        if self.holds_stored_html(row):
            return row.html
        return render_markdown(row.markdown)

    def row_page(
        self,
        request: HttpRequest,
        row: Any,
        template: str,
        title: Any,
        **extra: Any,
    ) -> TemplateResponse:
        """Render one of this admin's own pages for a single row.

        Args:
            request: The current request.
            row: The row the page is about.
            template: The template to render.
            title: The page title.
            **extra: More for the template's context.

        Returns:
            The rendered page.
        """
        context = {
            **self.admin_site.each_context(request),
            "title": title,
            "opts": self.opts,
            "original": row,
            "html": self.output_for(row),
            **extra,
        }
        return TemplateResponse(request, template, context)

    def get_allowed_row(
        self, request: HttpRequest, object_id: str, permission: str | None = None
    ):
        """Find the row a page is about, once the caller may see it.

        The permission is asked first, so an account without it learns nothing
        of which rows exist, then the row is found, then the caller must be
        allowed to view it: acting on a row is no reason to read a draft.

        Args:
            request: The current request.
            object_id: The primary key of the row.
            permission: The permission the page needs besides viewing, or
                ``None`` for the preview.

        Returns:
            The row.

        Raises:
            PermissionDenied: The caller lacks ``permission`` or may not view the row.
            Http404: No row has that primary key.
        """
        if permission is not None and not request.user.has_perm(permission):
            raise PermissionDenied
        # Before the lookup, so a caller who may view none of them cannot tell
        # which ids exist from a 403 against a 404.
        if not self.has_view_permission(request):
            raise PermissionDenied
        row = self.get_object(request, object_id)
        if row is None:
            raise Http404
        if not self.has_view_permission(request, row):
            raise PermissionDenied
        return row

    def preview_view(self, request: HttpRequest, object_id: str) -> HttpResponse:
        """Show the rendering a reader will be served.

        This is not the editor's inline display, which approximates while
        somebody writes and knows nothing about the allow list. What this page
        shows is what publication stores. ``get_allowed_row`` answers 404 when
        no row has that primary key and 403 when the caller may not view it.

        Args:
            request: The current request.
            object_id: The primary key of the row to preview.

        Returns:
            The preview page.
        """
        row = self.get_allowed_row(request, object_id)
        return self.row_page(request, row, self.preview_template, _("Preview"))

    def confirm_view(
        self,
        request: HttpRequest,
        object_id: str,
        *,
        permission: str,
        act: Callable[[Any, Any], object],
        allowed: Callable[[Any], Any],
        template: str,
        title: Any,
        done: Any,
    ) -> HttpResponse:
        """Confirm on GET and act on POST.

        Writing and making something binding are different levels of trust, so
        the page checks ``permission`` itself rather than relying on the model
        or the ordinary change permission. A refusal is shown as a message on
        the row's own page, whether it comes when the page is asked for or when
        the act is. ``get_allowed_row`` answers 404 when no row has that primary
        key and 403 when the caller lacks ``permission`` or may not view the row.

        Args:
            request: The current request.
            object_id: The primary key of the row.
            permission: The permission the act needs.
            act: Called with the row and the caller to make the change.
            allowed: Called with the row, returns what to say when the row's
                state does not allow the act, or ``None`` when it does.
            template: The confirmation template.
            title: The page title.
            done: The message shown when the change was made.

        Returns:
            The confirmation page on GET, or a redirect to the row's page.
        """
        row = self.get_allowed_row(request, object_id, permission)
        row_page = HttpResponseRedirect(
            reverse(
                f"admin:{self.opts.app_label}_{self.opts.model_name}_change",
                args=[row.pk],
            )
        )
        refusal = allowed(row)
        if refusal is not None:
            messages.error(request, refusal)
            return row_page
        if request.method == "POST":
            try:
                act(row, request.user)
            except PublishError as exc:
                messages.error(request, str(exc))
            else:
                messages.success(request, done(row) if callable(done) else done)
            return row_page
        return self.row_page(
            request, row, template, title, **self.get_confirmation_context(row)
        )

    def get_confirmation_context(self, row: Any) -> dict:
        """Return what the confirmation page says about the act, beyond the row."""
        return {}


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    """The documents list and each document's page.

    Every column is read from one annotation and one prefetch, so the list
    costs the same number of queries however many documents it shows (#39).
    """

    list_display = [
        "name",
        "kind",
        "enforced",
        "current_version",
        "in_force_since",
        "published_by",
        "published_version_count",
    ]
    list_filter = ["kind", "enforced"]
    search_fields = ["name", "slug"]
    prepopulated_fields = {"slug": ("name",)}

    def fixes_slug(self, document: Any) -> bool:
        """Say whether the document's slug can no longer change.

        Asked more than once while a page is built, so the answer is kept on the
        instance for the request.

        Args:
            document: The document the page shows.

        Returns:
            Whether it is declared or has a published version.
        """
        if not hasattr(document, "slug_is_fixed"):
            document.slug_is_fixed = (
                document.slug in declared_documents() or self.has_published(document)
            )
        return bool(document.slug_is_fixed)

    def has_published(self, document: Any) -> bool:
        """Say whether the document has a published version, once per request.

        Args:
            document: The document the page shows.

        Returns:
            Whether any of its versions is published.
        """
        if not hasattr(document, "has_published_version"):
            document.has_published_version = document.versions.published().exists()
        return bool(document.has_published_version)

    def get_readonly_fields(self, request, obj=None):
        """Show read-only what this person may not change on this document.

        The slug once it is fixed. ``enforced`` on a notice, which is never
        enforced. Once the document has a published version, changing its kind
        or switching its enforcement off decides who is asked to agree and who
        is stopped, so without ``publish_version`` the kind is read-only, and so
        is ``enforced`` while it is on (ADR 0033).
        """
        readonly = list(super().get_readonly_fields(request, obj))
        if obj is None:
            return readonly
        if self.fixes_slug(obj):
            readonly.append("slug")
        may_publish = request.user.has_perm("mvp_compliance.publish_version")
        if not may_publish and self.has_published(obj):
            readonly.append("kind")
            if obj.enforced:
                readonly.append("enforced")
        if obj.kind == Document.Kind.NOTICE and "enforced" not in readonly:
            readonly.append("enforced")
        return readonly

    def render_change_form(
        self, request, context, add=False, change=False, form_url="", obj=None
    ):
        """Offer to start a version when nothing is in force (FS-002 US-9)."""
        if obj is not None:
            version_admin = cast(VersionAdmin, self.admin_site.get_model_admin(Version))
            context["start_version_url"] = version_admin.start_version_url(request, obj)
        return super().render_change_form(
            request, context, add=add, change=change, form_url=form_url, obj=obj
        )

    def get_prepopulated_fields(self, request, obj=None):
        """Drop the prepopulation when the slug is read-only.

        Django indexes the form by every prepopulated field, and a read-only
        field is not on it, so leaving the entry in raises ``KeyError``.
        """
        if "slug" in self.get_readonly_fields(request, obj):
            return {}
        return super().get_prepopulated_fields(request, obj)

    def get_queryset(self, request):
        """Annotate the published count and prefetch the version in force (#39)."""
        queryset = super().get_queryset(request)
        queryset = queryset.annotate(
            published_version_count=Count(
                "versions",
                filter=Q(
                    versions__status__in=[
                        Version.Status.CURRENT,
                        Version.Status.SUPERSEDED,
                    ]
                ),
                distinct=True,
            )
        )
        return queryset.prefetch_related(
            Prefetch(
                "versions",
                queryset=Version.objects.current().select_related("publisher"),
                to_attr="current_versions",
            )
        )

    def version_in_force(self, document: Any) -> Version | None:
        """Return the document's current version from the prefetch in ``get_queryset``.

        Args:
            document: A document fetched through this admin's queryset.

        Returns:
            The version in force, or ``None`` when nothing has been published.
        """
        versions = document.current_versions
        return versions[0] if versions else None

    @admin.display(description=_("Current version"))
    def current_version(self, document: Document):
        """Link to the version in force, or say that there is none.

        Args:
            document: A document fetched through this admin's queryset.

        Returns:
            A link to the version's own page, or a note that no version is in force.
        """
        version = self.version_in_force(document)
        if version is None:
            return _("No version in force")
        url = reverse("admin:mvp_compliance_version_change", args=[version.pk])
        return format_html(
            '<a href="{}">{}</a>',
            url,
            _("Version %(number)s") % {"number": version.number},
        )

    @admin.display(description=_("In force since"))
    def in_force_since(self, document: Document) -> datetime | None:
        """Return when the version in force was published.

        Args:
            document: A document fetched through this admin's queryset.

        Returns:
            The publication time, or ``None`` when nothing has been published.
        """
        version = self.version_in_force(document)
        return version.published_at if version else None

    @admin.display(description=_("Published by"))
    def published_by(self, document: Document) -> str | None:
        """Return who published the version in force.

        Args:
            document: A document fetched through this admin's queryset.

        Returns:
            The version's ``publisher_display``, or ``None`` when nothing has been
            published.
        """
        version = self.version_in_force(document)
        return version.publisher_display if version else None

    @admin.display(
        description=_("Published versions"), ordering="published_version_count"
    )
    def published_version_count(self, document: Any):
        """Count the current and superseded versions. A draft has no legal standing.

        Args:
            document: A document fetched through this admin's queryset.

        Returns:
            The number of versions of the document ever published.
        """
        return document.published_version_count


@admin.register(Version)
class VersionAdmin(RowPagesMixin, admin.ModelAdmin):
    """Writing, previewing and publishing versions (FS-002).

    A version is only added from a document, a published version has no
    editable form, and publishing, locking for translation and returning to
    draft each have a confirmation page behind the ``publish_version``
    permission.
    """

    form = VersionForm
    readonly_fields = [
        "version_number",
        "status",
        "published_at",
        "published_by",
        "stored_wording",
        "translation_list",
    ]
    list_display = [
        "document",
        "version_number",
        "status",
        "published_at",
        "published_by",
    ]
    list_select_related = ["document", "publisher"]
    list_filter = ["document", "status", MissingTranslationFilter]
    search_fields = ["document__name"]
    ordering = ["document", F("published_at").desc(nulls_first=True), "-pk"]

    def get_fields(self, request, obj=None):
        """Show the translations only on a pending or published version.

        They are listed when the site offers a language or the version has a
        translation to keep.
        """
        fields = list(super().get_fields(request, obj))
        if obj is None or not obj.is_published:
            fields = [name for name in fields if name != "stored_wording"]
        shown = (
            obj is not None
            and not obj.is_draft
            and (offered_languages() or obj.translations.exists())
        )
        if not shown and "translation_list" in fields:
            fields.remove("translation_list")
        return fields

    @admin.display(description=_("Wording a reader is served"))
    def stored_wording(self, version: Version) -> str:
        """Show the HTML stored when this version was published, as a reader sees it.

        Args:
            version: The published version the page shows.

        Returns:
            The stored HTML, which the renderer sanitised when it was stored.
        """
        return mark_safe(version.html)  # noqa: S308 - sanitised when stored

    @admin.display(description=_("Translations"))
    def translation_list(self, version: Version) -> str:
        """List each offered language with its translation or a way to add one.

        A translation in a language the site no longer offers, or that has
        become the main language, is kept and listed with a ``data-`` hook
        marking it and a note saying which of the two it is.

        Args:
            version: The pending or published version the page shows.

        Returns:
            A list with a row per language.
        """
        wordings: dict[str, Translation] = {}
        for translation in version.translations.order_by("published_at", "pk"):
            held = wordings.get(translation.language)
            if (
                held is None
                or translation.status == Translation.Status.CURRENT
                or held.status != Translation.Status.CURRENT
            ):
                wordings[translation.language] = translation
        offered = dict(offered_languages())
        kept = [code for code in wordings if code not in offered]
        rows = [
            self.translation_row(version, code, name, wordings.get(code), False)
            for code, name in offered.items()
        ] + [
            self.translation_row(
                version, code, language_name(code), wordings[code], True
            )
            for code in kept
        ]
        return format_html(
            "<ul data-translations>{}</ul>",
            format_html_join("", "{}", [(row,) for row in rows]),
        )

    def translation_row(
        self,
        version: Version,
        code: str,
        name: str,
        translation: Translation | None,
        kept: bool,
    ) -> str:
        """Build the row for one language.

        Args:
            version: The version the page shows.
            code: The language's code.
            name: The language's name.
            translation: The wording to link, or ``None`` when there is none.
            kept: Whether the language is no longer offered, so a wording in
                it is kept but cannot be added to.

        Returns:
            The row as safe HTML.
        """
        links = []
        if translation is not None:
            links.append(
                format_html(
                    '<a href="{}">{}</a>',
                    reverse(
                        "admin:mvp_compliance_translation_change",
                        args=[translation.pk],
                    ),
                    translation.get_status_display(),
                )
            )
        if not kept and (
            translation is None or translation.status == Translation.Status.CURRENT
        ):
            links.append(
                format_html(
                    '<a href="{}">{}</a>',
                    f"{reverse('admin:mvp_compliance_translation_add')}"
                    f"?version={version.pk}&language={code}",
                    _("Correct") if translation is not None else _("Add"),
                )
            )
        return format_html(
            '<li data-translation-language="{}"{}>{}: {}{}</li>',
            code,
            mark_safe(" data-translation-kept") if kept else "",
            name,
            format_html_join(" ", "{}", [(link,) for link in links])
            if links
            else _("No translation"),
            format_html(' <span class="help">{}</span>', kept_language_note(code))
            if kept
            else "",
        )

    @admin.display(description=_("number"), ordering="published_at")
    def version_number(self, version: Version):
        """Return the number a version was published under, or "Draft" until it has one.

        Args:
            version: The version the row or page shows.

        Returns:
            The version's number, or the translated word for a draft.
        """
        return version.number or _("Draft")

    @admin.display(description=_("Published by"))
    def published_by(self, version: Version) -> str | None:
        """Return who published this version.

        Args:
            version: The version the row or page shows.

        Returns:
            The version's ``publisher_display``, which is ``None`` for a draft.
        """
        return version.publisher_display

    def has_delete_permission(self, request, obj=None):
        """Refuse deleting a published version, which ``Version.delete()`` would refuse."""
        if obj is not None and obj.is_published:
            return False
        return super().has_delete_permission(request, obj)

    def get_deleted_objects(self, objs: Any, request: HttpRequest):
        """Leave a version's translations out of the permissions a discard needs.

        Discarding a draft or pending version takes its translations with it,
        and that is the version's own permission: a translation put live on it
        cannot be deleted by itself (FS-003 US-3, US-13).

        Args:
            objs: The versions being deleted.
            request: The current request.

        Returns:
            Django's four values, with translations removed from the
            permissions still missing.
        """
        to_delete, model_count, perms_needed, protected = super().get_deleted_objects(
            objs, request
        )
        perms_needed.discard(Translation._meta.verbose_name)
        return to_delete, model_count, perms_needed, protected

    def has_change_permission(self, request, obj=None):
        """Refuse changing a published or pending version, so Django serves its read-only page."""
        if obj is not None and not obj.is_draft:
            return False
        return super().has_change_permission(request, obj)

    def changeform_view(
        self,
        request: HttpRequest,
        object_id: str | None = None,
        form_url: str = "",
        extra_context: dict[str, Any] | None = None,
    ) -> HttpResponse:
        """Turn a save of a version locked or published meanwhile into a message.

        Somebody who is typing while another editor locks or publishes the draft
        would otherwise be answered with a bare 403 and lose their text. They are
        sent to the version's own page with a message and what they typed.

        Args:
            request: The current request.
            object_id: The primary key of the version, ``None`` when adding.
            form_url: Passed on to Django.
            extra_context: Passed on to Django.

        Returns:
            The response Django gives, or a redirect to the read-only page.
        """
        if request.method == "POST" and object_id is not None:
            version = self.get_object(request, unquote(object_id))
            if (
                version is not None
                and not version.is_draft
                and self.has_view_permission(request, version)
                and request.user.has_perm("mvp_compliance.change_version")
            ):
                messages.error(
                    request,
                    format_html(
                        "{} <pre>{}</pre>",
                        _(
                            "This version was locked for translation or published "
                            "while you were editing, so your changes were not "
                            "saved. What you wrote, as far as a message can hold "
                            "it, is below."
                        ),
                        request.POST.get("markdown", "")[:1500],
                    ),
                )
                return HttpResponseRedirect(
                    reverse("admin:mvp_compliance_version_change", args=[version.pk])
                )
        return super().changeform_view(request, object_id, form_url, extra_context)

    def has_add_permission(self, request):
        """Allow adding only when the query string names a document (FS-002 US-8)."""
        if not super().has_add_permission(request):
            return False
        return self.document_from(request.GET.get("document")) is not None

    def start_version_url(
        self, request: HttpRequest, document: Document | None
    ) -> str | None:
        """Return the add form for a document with nothing in force (FS-002 US-9).

        A document with a version in force starts its next version from that
        version's page, so it is offered nothing here.

        Args:
            request: The request, whose user must be allowed to add versions.
            document: The document, or ``None`` when none was named.

        Returns:
            The add form's address with the document named, or ``None``.
        """
        if document is None or document.current is not None:
            return None
        if not super().has_add_permission(request):
            return None
        return f"{reverse('admin:mvp_compliance_version_add')}?document={document.pk}"

    def changelist_view(self, request, extra_context=None):
        """Offer to start a version from a narrowed history (FS-002 US-9)."""
        document = self.document_from(request.GET.get("document__id__exact"))
        extra_context = {
            **(extra_context or {}),
            "start_version_url": self.start_version_url(request, document),
        }
        return super().changelist_view(request, extra_context)

    def render_change_form(
        self, request, context, add=False, change=False, form_url="", obj=None
    ):
        """Hide Save and add another."""
        # Its redirect drops the query string naming the document, landing on a
        # form has_add_permission() refuses (FS-002 US-8).
        context["show_save_and_add_another"] = False
        return super().render_change_form(
            request, context, add=add, change=change, form_url=form_url, obj=obj
        )

    def get_changeform_initial_data(self, request):
        """Start a new version from the wording of the version in force."""
        initial = super().get_changeform_initial_data(request)
        document = self.document_from(initial.get("document"))
        if document is not None and document.current is not None:
            initial["markdown"] = document.current.markdown
        return initial

    def document_from(self, document_id: Any) -> Document | None:
        """Return the document a query string names.

        The value comes straight off the query string, so it can be anything.
        A lookup by an identifier that is not a number raises rather than
        finding nothing, and that would put a server error in front of
        somebody who mistyped a link.

        Args:
            document_id: The raw ``document`` value from the query string.

        Returns:
            The document, or ``None`` when the value names no document.
        """
        if not document_id:
            return None
        try:
            return Document.objects.filter(pk=document_id).first()
        except (ValueError, TypeError):
            return None

    def get_urls(self):
        """Add the preview, publish, lock and return pages."""
        urls = [
            path(
                "<int:object_id>/preview/",
                self.admin_site.admin_view(self.preview_view),
                name="mvp_compliance_version_preview",
            ),
            path(
                "<int:object_id>/publish/",
                self.admin_site.admin_view(self.publish_view),
                name="mvp_compliance_version_publish",
            ),
            path(
                "<int:object_id>/lock/",
                self.admin_site.admin_view(self.lock_view),
                name="mvp_compliance_version_lock",
            ),
            path(
                "<int:object_id>/return-to-draft/",
                self.admin_site.admin_view(self.return_to_draft_view),
                name="mvp_compliance_version_return_to_draft",
            ),
        ]
        return urls + super().get_urls()

    preview_template = "admin/mvp_compliance/version/preview.html"

    def holds_stored_html(self, version):
        """Read the stored HTML of a published version, never a fresh rendering."""
        return version.is_published

    def get_confirmation_context(self, version: Version) -> dict:
        """Say what publishing, locking or returning this version will do.

        Args:
            version: The version the page is about.

        Returns:
            ``replaces``: the version in force it would replace, ``asks_everyone``:
            whether publishing it stops every signed-in person who has not
            agreed to it, on a site that has switched the check on, and
            ``live_languages``: the languages with a wording put live on it,
            which go live with it when it is pending.
        """
        document = version.document
        replaces = document.versions.current().exclude(pk=version.pk).first()
        live = (
            version.translations.filter(status=Translation.Status.CURRENT)
            .order_by("language")
            .values_list("language", flat=True)
        )
        return {
            "replaces": replaces,
            "asks_everyone": document.enforced
            and document.kind == Document.Kind.AGREED,
            "live_languages": [language_name(code) for code in live],
        }

    def publish_view(self, request: HttpRequest, object_id: str) -> HttpResponse:
        """Confirm on GET and publish on POST, behind ``publish_version``.

        Args:
            request: The current request.
            object_id: The primary key of the version to publish.

        Returns:
            The confirmation page on GET, or a redirect to the version's page.
        """
        return self.confirm_view(
            request,
            object_id,
            permission="mvp_compliance.publish_version",
            act=lambda version, user: version.publish(publisher=user),
            allowed=lambda version: (
                _("This version has already been published.")
                if version.is_published
                else None
            ),
            template="admin/mvp_compliance/version/publish_confirmation.html",
            title=_("Publish"),
            done=lambda version: (
                _("Version %(number)s of %(document)s is now published.")
                % {"number": version.number, "document": version.document}
            ),
        )

    def lock_view(self, request: HttpRequest, object_id: str) -> HttpResponse:
        """Confirm on GET and lock the draft for translation on POST.

        Args:
            request: The current request.
            object_id: The primary key of the draft to lock.

        Returns:
            The confirmation page or a redirect to the version's page.
        """
        return self.confirm_view(
            request,
            object_id,
            permission="mvp_compliance.publish_version",
            act=lambda version, user: version.lock_for_translation(user),
            allowed=lambda version: (
                None
                if version.is_draft
                else _("Only a draft can be locked for translation.")
            ),
            template="admin/mvp_compliance/version/lock_confirmation.html",
            title=_("Lock for translation"),
            done=_("The version is locked for translation."),
        )

    def return_to_draft_view(
        self, request: HttpRequest, object_id: str
    ) -> HttpResponse:
        """Confirm on GET and return the version to a draft on POST.

        Args:
            request: The current request.
            object_id: The primary key of the pending version to return.

        Returns:
            The confirmation page or a redirect to the version's page.
        """
        return self.confirm_view(
            request,
            object_id,
            permission="mvp_compliance.publish_version",
            act=lambda version, user: version.return_to_draft(user),
            allowed=lambda version: (
                None
                if version.status == Version.Status.PENDING
                else _("Only a version locked for translation can return.")
            ),
            template="admin/mvp_compliance/version/return_to_draft_confirmation.html",
            title=_("Return to draft"),
            done=_("The version is a draft again."),
        )


@admin.register(Translation)
class TranslationAdmin(RowPagesMixin, admin.ModelAdmin):
    """Writing, previewing and putting live a wording of a version in a language.

    Modelled on :class:`VersionAdmin`. A wording is only added from a pending
    or published version in an offered language, a wording that is not a draft
    has no editable form and cannot be deleted, and putting one live has a
    confirmation page behind ``publish_translation`` alone.
    """

    form = TranslationForm
    readonly_fields = [
        "translating",
        "language_offered",
        "status",
        "live_since",
        "put_live_by",
        "stored_wording",
    ]
    list_display = [
        "version",
        "language",
        "status",
        "live_since",
        "put_live_by",
    ]
    list_select_related = ["version__document", "publisher"]
    list_filter = ["language", "status"]
    search_fields = ["version__document__name"]

    def get_queryset(self, request):
        """Annotate when each wording was replaced, so the list reads one query for all."""
        return cast(
            TranslationQuerySet, super().get_queryset(request)
        ).with_replaced_at()

    @admin.display(description=_("Translating"))
    def translating(self, translation: Translation) -> str:
        """Say which version and language this wording is for.

        Args:
            translation: The wording the page shows.

        Returns:
            The version with the language's name.
        """
        return _("%(version)s into %(language)s") % {
            "version": translation.version,
            "language": translation.language_name,
        }

    @admin.display(description=_("Language offered"))
    def language_offered(self, translation: Translation) -> str:
        """Say why the site no longer offers this wording's language (FS-003 US-16).

        Args:
            translation: A wording in a language the site no longer offers.

        Returns:
            The reason, in words.
        """
        return kept_language_note(translation.language)

    @admin.display(description=_("Live since"))
    def live_since(self, translation: Translation):
        """Return when a reader could first have been served this wording.

        Args:
            translation: The wording the row or page shows.

        Returns:
            The moment, or ``None`` when no reader has been served it.
        """
        return translation.live_since

    @admin.display(description=_("Put live by"))
    def put_live_by(self, translation: Translation) -> str | None:
        """Return who put this wording live.

        Args:
            translation: The wording the row or page shows.

        Returns:
            The wording's ``publisher_display``, ``None`` for a draft.
        """
        return translation.publisher_display

    @admin.display(description=_("Wording a reader is served"))
    def stored_wording(self, translation: Translation) -> str:
        """Show the HTML stored when this wording was put live.

        Args:
            translation: The wording the page shows.

        Returns:
            The stored HTML, which the renderer sanitised when it was stored.
            Nothing for a draft, which has none.
        """
        return mark_safe(translation.html)  # noqa: S308 - sanitised when stored

    def get_fields(self, request, obj=None):
        """Show the form's fields on a draft and the stored wording on the rest.

        The summary is left out when the version has none to translate.
        """
        if obj is None:
            fields = ["version", "language", "markdown", "summary"]
            version = self.version_from(request.GET.get("version"))
        elif obj.status == Translation.Status.DRAFT:
            fields = ["translating", "markdown", "summary"]
            version = obj.version
        else:
            fields = [
                "translating",
                "status",
                "live_since",
                "put_live_by",
                "markdown",
                "summary",
                "stored_wording",
            ]
            version = obj.version
        if version is not None and not version.summary.strip():
            fields.remove("summary")
        if obj is not None and not obj.is_offered:
            fields.insert(fields.index("translating") + 1, "language_offered")
        return fields

    def has_change_permission(self, request, obj=None):
        """Refuse changing a wording that is not a draft, so Django serves its read-only page."""
        if obj is not None and obj.is_frozen:
            return False
        return super().has_change_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        """Refuse deleting a wording that is not a draft."""
        if obj is not None and obj.status != Translation.Status.DRAFT:
            return False
        return super().has_delete_permission(request, obj)

    def has_add_permission(self, request):
        """Allow adding only for a pending or published version and an offered language."""
        if not super().has_add_permission(request):
            return False
        return self.version_from(
            request.GET.get("version")
        ) is not None and request.GET.get("language") in dict(offered_languages())

    def version_from(self, version_id: Any) -> Version | None:
        """Return the pending or published version a query string names.

        The value comes straight off the query string, so it can be anything.

        Args:
            version_id: The raw ``version`` value from the query string.

        Returns:
            The version, or ``None`` when the value names no version that can
            be translated.
        """
        if not version_id:
            return None
        try:
            return (
                Version.objects.exclude(status=Version.Status.DRAFT)
                .filter(pk=version_id)
                .first()
            )
        except (ValueError, TypeError):
            return None

    def get_changeform_initial_data(self, request):
        """Start a new wording from the wording it will replace."""
        initial = super().get_changeform_initial_data(request)
        current = self.current_wording(request)
        if current is not None:
            initial["markdown"] = current.markdown
            initial["summary"] = current.summary
        return initial

    def current_wording(self, request: HttpRequest) -> Translation | None:
        """Return the wording in force for the version and language the address names.

        Args:
            request: The current request.

        Returns:
            The current translation, or ``None`` when there is none or the
            address names no version.
        """
        version = self.version_from(request.GET.get("version"))
        if version is None:
            return None
        return version.translations.filter(
            language=request.GET.get("language"), status=Translation.Status.CURRENT
        ).first()

    def render_change_form(
        self, request, context, add=False, change=False, form_url="", obj=None
    ):
        """Hide Save and add another, and name a correction as one."""
        # Its redirect drops the query string naming the version and language,
        # landing on a form has_add_permission() refuses.
        context["show_save_and_add_another"] = False
        if add and self.current_wording(request) is not None:
            context["title"] = _("Correct a translation")
        return super().render_change_form(
            request, context, add=add, change=change, form_url=form_url, obj=obj
        )

    def get_urls(self):
        """Add the preview and publish pages."""
        urls = [
            path(
                "<int:object_id>/preview/",
                self.admin_site.admin_view(self.preview_view),
                name="mvp_compliance_translation_preview",
            ),
            path(
                "<int:object_id>/publish/",
                self.admin_site.admin_view(self.publish_view),
                name="mvp_compliance_translation_publish",
            ),
        ]
        return urls + super().get_urls()

    preview_template = "admin/mvp_compliance/translation/preview.html"

    def holds_stored_html(self, translation):
        """Read the stored HTML of a wording that has been put live."""
        return translation.is_frozen

    def publish_view(self, request: HttpRequest, object_id: str) -> HttpResponse:
        """Confirm on GET and put the wording live on POST, behind its own permission.

        Args:
            request: The current request.
            object_id: The primary key of the wording to put live.

        Returns:
            The confirmation page on GET, or a redirect to the wording's page.
        """
        return self.confirm_view(
            request,
            object_id,
            permission="mvp_compliance.publish_translation",
            act=lambda translation, user: translation.publish(publisher=user),
            allowed=lambda translation: (
                _("This wording has already been put live.")
                if translation.is_frozen
                else None
            ),
            template="admin/mvp_compliance/translation/publish_confirmation.html",
            title=_("Put live"),
            done=lambda translation: (
                _("The %(language)s wording of %(version)s is now live.")
                % {
                    "language": translation.language_name,
                    "version": translation.version,
                }
            ),
        )


@admin.register(Disclosure)
class DisclosureAdmin(admin.ModelAdmin):
    """The one route that produces everything held about a person.

    Gated on ``produce_disclosure`` alone. Holding every other permission this
    package defines, including the proxy's own ``view_disclosure``, grants
    nothing here (docs/adr/0011-producing-what-is-held-is-an-admin-page-behind-its-own-permission.md).
    """

    def has_view_permission(self, request, obj=None):
        """Allow only holders of ``produce_disclosure``."""
        return request.user.has_perm("mvp_compliance.produce_disclosure")

    def has_module_permission(self, request):
        """Show the admin index entry only to holders of ``produce_disclosure``."""
        return self.has_view_permission(request)

    def has_add_permission(self, request):
        """Refuse adding."""
        return False

    def has_change_permission(self, request, obj=None):
        """Refuse changing."""
        return False

    def has_delete_permission(self, request, obj=None):
        """Refuse deleting."""
        return False

    def get_urls(self):
        """Serve the one page and nothing else."""
        # super() is never called: Django's change view loads the row before any
        # permission check, so its addresses would read any acceptance by pk
        # (FS-010 US-4).
        return [
            path(
                "",
                self.admin_site.admin_view(self.changelist_view),
                name="mvp_compliance_disclosure_changelist",
            )
        ]

    def changelist_view(self, request, extra_context=None):
        """Produce the answer for the person the form names."""
        # No ChangeList and no queryset over acceptances, and the refusal comes
        # before anything about the person is read, the same for everybody
        # (FS-010 US-4).
        if not self.has_view_permission(request):
            raise PermissionDenied

        form = DisclosureForm(request.GET or None)
        record = None
        if form.is_bound and form.is_valid() and form.cleaned_data["subject"]:
            record = produce(resolve_subject(form.cleaned_data["subject"]))

        context = {
            **self.admin_site.each_context(request),
            "title": _("Everything held about a person"),
            "opts": self.opts,
            "form": form,
            "record": record,
        }
        return TemplateResponse(
            request, "admin/mvp_compliance/disclosure/produce.html", context
        )
