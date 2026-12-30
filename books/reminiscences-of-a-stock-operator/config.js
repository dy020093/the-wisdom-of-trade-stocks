var DITTO_SCRIPT_BASE = (function () {
  var cs = document.currentScript;
  if (!cs || !cs.src) {
    return "";
  }
  var src = cs.src.split("#")[0].split("?")[0];
  return src.slice(0, src.lastIndexOf("/") + 1);
})();

var CONFIG = {
  document_title: "股票大作手回忆录",

  base_path: DITTO_SCRIPT_BASE,

  index: "README.md",

  sidebar_file: "sidebar.md",

  content_revision: "20251019-images",

  base_url:
    "https://github.com/dy020093/the-wisdom-of-trade-stocks/edit/master/books/reminiscences-of-a-stock-operator",
};

addConfig(ditto, CONFIG);

function addConfig(obj, conf) {
  Object.keys(conf).forEach(function (key) {
    obj[key] = conf[key];
  });
}
