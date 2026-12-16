var DITTO_SCRIPT_BASE = (function () {
  var cs = document.currentScript;
  if (!cs || !cs.src) {
    return "";
  }
  var src = cs.src.split("#")[0].split("?")[0];
  return src.slice(0, src.lastIndexOf("/") + 1);
})();

var CONFIG = {
  document_title: "日本蜡烛图技术（第2版）",

  base_path: DITTO_SCRIPT_BASE,

  index: "README.md",

  sidebar_file: "sidebar.md",

  content_revision: "20251207-epub",

  base_url:
    "https://github.com/dy020093/the-wisdom-of-trade-stocks/edit/master/books/japanese-candlestick-techniques",
};

addConfig(ditto, CONFIG);

function addConfig(obj, conf) {
  Object.keys(conf).forEach(function (key) {
    obj[key] = conf[key];
  });
}
