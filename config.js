var DITTO_SCRIPT_BASE = (function () {
  var cs = document.currentScript;
  if (!cs || !cs.src) {
    return "";
  }
  var src = cs.src.split("#")[0].split("?")[0];
  return src.slice(0, src.lastIndexOf("/") + 1);
})();

var CONFIG = {
  // your website's title
  document_title: "炒股的智慧",

  // index page
  index: "README.md",

  // sidebar file
  sidebar_file: "sidebar.md",

  content_revision: "20251019-epub",

  // where the docs are actually stored on github - so you can edit
  base_url: "https://github.com/dy020093/the-wisdom-of-trade-stocks/edit/master",
};

// **************************
// DON'T EDIT FOLLOWING CODES
// **************************

addConfig(ditto, CONFIG);

function addConfig(obj, conf) {
  Object.keys(conf).forEach(function (key) {
    obj[key] = conf[key];
  });
}

