# -*- coding: utf-8 -*-
"""Create index.html, config.js, README.md for a Ditto book."""

from pathlib import Path

INDEX_HTML = """<!DOCTYPE html>
<html>
<head>
  <meta http-equiv="Content-Type" content="text/html; charset=UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <link rel="stylesheet" href="../../app/bower_components/normalize-css/normalize.css">
  <link rel="stylesheet" href="../../css/app.css">
  <title>{title}</title>
  <link rel="shortcut icon" href="../../images/cover.jpg" type="image/jpeg">
  <link rel="icon" href="../../images/cover.jpg" type="image/jpeg">
  <script src="../../js/jquery-1.11.0.min.js"></script>
  <script src="../../js/jquery-ui.min.js"></script>
  <script src="../../js/marked.js"></script>
  <script src="../../js/store.js"></script>
  <script src="../../js/ditto.js?v=0.8"></script>
  <script src="../../js/prism.js"></script>
</head>
<body>
  <div id="sidebar"></div>
  <div id="content"></div>
  <div id="back_to_top">back to top</div>
  <div id="edit">edit</div>
  <div id="loading">Loading ...</div>
  <div id="error">Opps! ... File not found!</div>
  <div id="flip"><div id="pageup">上一章</div><div id="pagedown">下一章</div></div>
  <div class="progress-indicator-2"></div>

  <script src="config.js"></script>
  <script>
    ditto.run();
  </script>
  <noscript>
    <p>{noscript}</p>
  </noscript>
</body>
</html>
"""

CONFIG_JS = """var DITTO_SCRIPT_BASE = (function () {{
  var cs = document.currentScript;
  if (!cs || !cs.src) {{
    return "";
  }}
  var src = cs.src.split("#")[0].split("?")[0];
  return src.slice(0, src.lastIndexOf("/") + 1);
}})();

var CONFIG = {{
  document_title: "{title}",

  base_path: DITTO_SCRIPT_BASE,

  index: "README.md",

  sidebar_file: "sidebar.md",

  content_revision: "20251207-epub",

  base_url:
    "https://github.com/dy020093/the-wisdom-of-trade-stocks/edit/master/books/{slug}",
}};

addConfig(ditto, CONFIG);

function addConfig(obj, conf) {{
  Object.keys(conf).forEach(function (key) {{
    obj[key] = conf[key];
  }});
}}
"""


def scaffold(book_dir: Path, *, title: str, slug: str, readme: str, noscript: str) -> None:
    book_dir.mkdir(parents=True, exist_ok=True)
    (book_dir / "index.html").write_text(
        INDEX_HTML.format(title=title, noscript=noscript),
        encoding="utf-8",
    )
    (book_dir / "config.js").write_text(CONFIG_JS.format(title=title, slug=slug), encoding="utf-8")
    (book_dir / "README.md").write_text(readme.strip() + "\n", encoding="utf-8")
    (book_dir / "docs").mkdir(parents=True, exist_ok=True)