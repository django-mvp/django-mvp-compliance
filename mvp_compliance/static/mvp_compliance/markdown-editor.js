/* The toolbar comes from `data-toolbar`, never from here, so it is the widget's own
 * list. No preview control: the preview is a server-rendered page (FS-002 US-4). */
(function () {
  "use strict";

  // The page shows the document's name as its only level-1 heading, so the
  // heading control starts at level 2 and steps ## -> ### -> #### -> none.
  function stepHeading(editor) {
    var cm = editor.codemirror;
    var from = cm.getCursor("from").line;
    var to = cm.getCursor("to").line;
    for (var line = from; line <= to; line++) {
      var text = cm.getLine(line);
      // A heading is hashes followed by a space or the end of the line, so
      // "#1 reason" is plain text.
      var match = /^(#{1,6})(\s+|$)/.exec(text) || ["", ""];
      var level = match[1].length;
      var next = level < 2 ? 2 : level < 4 ? level + 1 : 0;
      var prefix = next ? new Array(next + 1).join("#") + " " : "";
      cm.replaceRange(
        prefix,
        { line: line, ch: 0 },
        { line: line, ch: level ? match[0].length : 0 }
      );
    }
    cm.focus();
  }

  var ACTIONS = {
    heading: stepHeading,
    bold: "toggleBold",
    italic: "toggleItalic",
    "unordered-list": "toggleUnorderedList",
    "ordered-list": "toggleOrderedList",
    link: "drawLink",
    quote: "toggleBlockquote",
  };

  function buildToolbar(entries) {
    return entries.map(function (entry) {
      return {
        name: entry.name,
        action:
          typeof ACTIONS[entry.name] === "function"
            ? ACTIONS[entry.name]
            : EasyMDE[ACTIONS[entry.name]],
        className: "mvp-compliance-toolbar-" + entry.name,
        title: entry.title,
      };
    });
  }

  document.addEventListener("DOMContentLoaded", function () {
    document
      .querySelectorAll("[data-mvp-compliance-markdown-editor]")
      .forEach(function (textarea) {
        var toolbar = buildToolbar(JSON.parse(textarea.dataset.toolbar));
        new EasyMDE({
          element: textarea,
          toolbar: toolbar,
          spellChecker: false,
          status: false,
        });
      });
  });
})();
