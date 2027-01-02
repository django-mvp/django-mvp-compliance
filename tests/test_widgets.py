"""The editor widget's declared toolbar and what it puts on the page."""

import html
import json
import re
from pathlib import Path

from django.apps import apps
from django.utils.functional import Promise

from mvp_compliance.widgets import MarkdownEditorWidget

STATIC_DIR = (
    Path(apps.get_app_config("mvp_compliance").path) / "static" / "mvp_compliance"
)


class TestMarkdownEditorWidget:
    def render(self) -> str:
        return MarkdownEditorWidget().render("markdown", "")

    def toolbar(self) -> list[dict]:
        rendered = self.render()
        match = re.search(r'data-toolbar="([^"]*)"', rendered)
        assert match, rendered
        return json.loads(html.unescape(match.group(1)))

    def test_it_carries_the_marker_attribute(self) -> None:
        assert "data-mvp-compliance-markdown-editor" in self.render()

    def test_the_declared_toolbar_is_exactly_these_seven_controls(self) -> None:
        names = [entry["name"] for entry in self.toolbar()]
        assert names == [
            "heading",
            "bold",
            "italic",
            "unordered-list",
            "ordered-list",
            "link",
            "quote",
        ]

    def test_it_offers_no_forbidden_control(self) -> None:
        names = {entry["name"] for entry in self.toolbar()}
        forbidden = {
            "image",
            "upload-image",
            "embed",
            "table",
            "tag",
            "raw-html",
            "code",
            "code-block",
        }
        assert names.isdisjoint(forbidden)

    def test_every_toolbar_label_is_translatable(self) -> None:
        for _name, label in MarkdownEditorWidget.TOOLBAR:
            assert isinstance(label, Promise)

    def test_media_orders_the_vendored_files_before_our_own(self) -> None:
        media = str(MarkdownEditorWidget().media)
        vendor_css = media.index("vendor/easymde/easymde.min.css")
        own_css = media.index("markdown-editor.css")
        vendor_js = media.index("vendor/easymde/easymde.min.js")
        own_js = media.index("markdown-editor.js")
        assert vendor_css < own_css
        assert vendor_js < own_js


class TestMarkdownEditorStaticAssets:
    def test_every_toolbar_control_is_wired_in_the_script(self) -> None:
        js = (STATIC_DIR / "markdown-editor.js").read_text()
        for name, _label in MarkdownEditorWidget.TOOLBAR:
            assert name in js

    def test_the_script_never_wires_up_a_preview_toggle(self) -> None:
        js = (STATIC_DIR / "markdown-editor.js").read_text()
        for forbidden in ("togglePreview", "toggleSideBySide", "toggleFullScreen"):
            assert forbidden not in js


class TestTheEditorAsksNobodyElseForAnything:
    CSS = (STATIC_DIR / "markdown-editor.css").read_text(encoding="utf-8")

    def test_every_control_has_an_icon_rule_that_draws_one(self) -> None:
        rules = re.findall(r"([^{}]+)\{([^}]*)\}", self.CSS)
        for control in MarkdownEditorWidget.TOOLBAR:
            name = control[0]
            drawn = [
                body
                for selectors, body in rules
                if f"mvp-compliance-toolbar-{name}::before" in selectors
                and "mask-image" in body
            ]
            assert drawn, name

    def test_no_stylesheet_and_no_script_of_the_widget_points_off_the_site(
        self,
    ) -> None:
        tags = str(MarkdownEditorWidget().media)
        paths = re.findall(r'(?:href|src)="([^"]+)"', tags)

        assert paths
        assert not [p for p in paths if p.startswith(("http", "//"))]
        assert not re.search(r"url\(\s*[\"']?(?:https?:)?//", self.CSS)

    def test_a_subclass_with_a_shorter_toolbar_reaches_the_page_in_order(self) -> None:
        class Short(MarkdownEditorWidget):
            TOOLBAR = MarkdownEditorWidget.TOOLBAR[:2]

        rendered = Short().render("markdown", "")
        match = re.search(r'data-toolbar="([^"]*)"', rendered)
        names = [entry["name"] for entry in json.loads(html.unescape(match.group(1)))]

        assert names == [control[0] for control in Short.TOOLBAR]
