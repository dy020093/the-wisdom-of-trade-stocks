var DITTO_SCRIPT_BASE = (function () {
  var cs = document.currentScript;
  if (!cs || !cs.src) {
    return "";
  }
  var src = cs.src.split("#")[0].split("?")[0];
  return src.slice(0, src.lastIndexOf("/") + 1);
})();

var CONFIG = {
  document_title: "涛动周期论",

  base_path: DITTO_SCRIPT_BASE,

  index: "README.md",

  sidebar_file: "sidebar.md",

  content_revision: "20261211-pdf",

  base_url:
    "https://github.com/dy020093/the-wisdom-of-trade-stocks/edit/master/books/taodong-cycle-theory",
};

addConfig(ditto, CONFIG);

function addConfig(obj, conf) {
  Object.keys(conf).forEach(function (key) {
    obj[key] = conf[key];
  });
}
