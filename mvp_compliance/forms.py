"""The forms this package's admin pages use."""

from typing import Any, cast

from django import forms
from django.utils.translation import gettext as translate
from django.utils.translation import gettext_lazy as _

from mvp_compliance.models import Translation, Version, offered_languages
from mvp_compliance.widgets import MarkdownEditorWidget


class VersionForm(forms.ModelForm):
    """Everything a compliance editor may supply for a version.

    ``Meta.fields`` is an explicit allow list: ``html`` is evidence
    ``Version.publish()`` produces (Article XII) and is never postable, and
    ``number``, ``status`` and ``published_at`` are already ``editable=False``
    on the model.
    """

    class Meta:
        model = Version
        fields = ["document", "markdown", "summary"]
        widgets = {"markdown": MarkdownEditorWidget}
        help_texts = {
            "markdown": _(
                "The wording of this version, written in Markdown. Start headings "
                "at level 2 (##): the page shows the document's name as its title."
            )
        }


class TranslationForm(forms.ModelForm):
    """Everything a translator may supply for a wording of a version.

    ``version`` and ``language`` are hidden fields on the add form, carried
    over from the address that opened it, and are absent on the change form,
    where they are shown read-only. The languages are read when the form is
    built, so a change to the site's ``LANGUAGES`` takes effect on the next
    request. The summary is only asked for when the version has one to
    translate. The add form offers only versions that are no longer drafts.
    """

    language = forms.ChoiceField(label=_("language"), widget=forms.HiddenInput)

    class Meta:
        model = Translation
        fields = ["version", "language", "markdown", "summary"]
        widgets = {
            "version": forms.HiddenInput,
            "markdown": MarkdownEditorWidget,
        }
        help_texts = {
            "markdown": _(
                "The translated wording, written in Markdown. Start headings at "
                "level 2 (##): the page shows the document's name as its title."
            )
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            self.fields.pop("language", None)
            self.fields.pop("version", None)
        else:
            cast(
                forms.ChoiceField, self.fields["language"]
            ).choices = offered_languages()
            cast(
                forms.ModelChoiceField, self.fields["version"]
            ).queryset = Version.objects.exclude(status=Version.Status.DRAFT)
        version = self.version()
        if version is not None and not version.summary.strip():
            self.fields.pop("summary", None)

    def version(self) -> "Version | None":
        """Find the version this form is about.

        Returns:
            The version of the instance, or the one the posted data or the
            initial data names. ``None`` when none is named or the value
            names no version.
        """
        if self.instance.pk:
            return cast(Version, self.instance.version)
        raw = self.data.get(self.add_prefix("version")) if self.is_bound else None
        raw = raw or self.initial.get("version")
        if isinstance(raw, Version):
            return raw
        if not raw:
            return None
        try:
            found: Version | None = Version.objects.filter(pk=raw).first()
        except (ValueError, TypeError):
            return None
        return found


class DisclosureForm(forms.Form):
    """Names who to produce everything held about.

    Free text rather than a picker: a removed account has no row left to
    choose, so the only way to ask about that person is the identifier their
    records still carry. Not bound to a model, because ``Disclosure`` carries
    no fields of its own to post.
    """

    subject = forms.CharField(
        required=False,
        label=_("Person"),
        help_text=_(
            "The account's login name or email address, or, for somebody "
            "whose account has since been removed, the identifier their "
            "records still carry."
        ),
    )


class DeleteAccountForm(forms.Form):
    """The person typing their own email address to say they mean it.

    Args:
        *args: Passed on to ``forms.Form``.
        expected: The text the person has to type: the email address of the
            account, or its username when it has none.
        asks_username: Whether ``expected`` is a username.
        **kwargs: Passed on to ``forms.Form``.

    Attributes:
        confirmation: The text the person typed.
    """

    confirmation = forms.CharField(
        strip=True,
        widget=forms.TextInput(attrs={"autocomplete": "off", "spellcheck": "false"}),
        error_messages={
            "required": _("Type your email address to confirm."),
        },
    )

    def __init__(
        self, *args: Any, expected: str, asks_username: bool = False, **kwargs: Any
    ) -> None:
        super().__init__(*args, **kwargs)
        self.expected = expected
        self.asks_username = asks_username
        label = (
            translate("To confirm, type your username, %(expected)s")
            if asks_username
            else translate("To confirm, type your email address, %(expected)s")
        )
        self.fields["confirmation"].label = label % {"expected": expected}
        if asks_username:
            self.fields["confirmation"].error_messages["required"] = translate(
                "Type your username to confirm."
            )

    def clean_confirmation(self) -> str:
        """Refuse anything but the expected text, ignoring case.

        Returns:
            The text as typed.

        Raises:
            forms.ValidationError: With the code ``mismatch``.
        """
        value: str = self.cleaned_data["confirmation"]
        if value.casefold() != self.expected.casefold():
            message = (
                translate("That is not your username. Type it exactly as shown.")
                if self.asks_username
                else translate(
                    "That is not your email address. Type it exactly as shown."
                )
            )
            raise forms.ValidationError(message, code="mismatch")
        return value
