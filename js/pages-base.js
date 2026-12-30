/*!
 * GitHub Pages 子路径适配
 *
 * 书库侧边栏与首页 README 中的跨书链接使用根绝对路径
 * （/books/<slug>/、/）。站点部署在自定义域名根路径时没有问题，
 * 但部署在 https://<user>.github.io/<repo>/ 子路径下时，
 * 根绝对路径会丢失仓库前缀。
 *
 * 本脚本自动识别站点根前缀（根部署时为 "/"，子路径部署时为
 * "/<repo>/"），改写页面内所有根绝对链接，并兜底拦截点击，
 * 使两种部署方式都能正常跳转。
 */
(function () {
  "use strict";

  function detectSiteBase() {
    var marker = "/js/pages-base.js";
    var src = "";

    if (document.currentScript && document.currentScript.src) {
      src = document.currentScript.src;
    } else {
      var scripts = document.getElementsByTagName("script");
      for (var i = scripts.length - 1; i >= 0; i--) {
        if (/pages-base\.js(\?|#|$)/.test(scripts[i].src)) {
          src = scripts[i].src;
          break;
        }
      }
    }

    if (src) {
      var path = new URL(src, location.href).pathname;
      var idx = path.indexOf(marker);
      if (idx >= 0) {
        return path.slice(0, idx + 1); // 始终以 "/" 结尾
      }
    }

    // 兜底：根据当前文档路径推断（书籍页位于 books/<slug>/ 下）
    var p = location.pathname;
    var bookMatch = p.match(/^(.*?\/)books\/[^/]+\/(?:index\.html)?$/);
    if (bookMatch) {
      return bookMatch[1];
    }
    var rootMatch = p.match(/^(.*?\/)(?:index\.html)?$/);
    return rootMatch ? rootMatch[1] : "/";
  }

  var SITE_BASE = detectSiteBase();
  window.PAGES_SITE_BASE = SITE_BASE;

  function isRootRelative(href) {
    return (
      typeof href === "string" &&
      href.charAt(0) === "/" &&
      href.charAt(1) !== "/" // 排除协议相对地址 //
    );
  }

  function prefixHref(href) {
    if (!isRootRelative(href)) {
      return href;
    }
    // 已经带过前缀（含根部署时 SITE_BASE 为 "/" 的情况）
    if (href.indexOf(SITE_BASE) === 0) {
      return href;
    }
    var base = SITE_BASE.replace(/\/$/, "");
    return base + href;
  }

  function rewriteAnchor(a) {
    if (!a || !a.getAttribute) {
      return;
    }
    var raw = a.getAttribute("href");
    if (!isRootRelative(raw)) {
      return;
    }
    var next = prefixHref(raw);
    if (next !== raw) {
      a.setAttribute("href", next);
    }
  }

  function rewriteWithin(root) {
    if (!root) {
      return;
    }
    if (root.querySelectorAll) {
      var nodes = root.querySelectorAll("a[href]");
      for (var i = 0; i < nodes.length; i++) {
        rewriteAnchor(nodes[i]);
      }
    }
    if (root.nodeType === 1 && root.matches && root.matches("a[href]")) {
      rewriteAnchor(root);
    }
  }

  function init() {
    rewriteWithin(document);

    // Ditto 会异步渲染侧边栏与正文，监听后续新增节点
    if (window.MutationObserver) {
      var observer = new MutationObserver(function (mutations) {
        for (var i = 0; i < mutations.length; i++) {
          var added = mutations[i].addedNodes;
          for (var j = 0; j < added.length; j++) {
            rewriteWithin(added[j]);
          }
        }
      });
      observer.observe(document.documentElement, {
        childList: true,
        subtree: true
      });
    }

    // 点击兜底：正常情况下 href 已被改写；这里防止极端时序遗漏
    document.addEventListener("click", function (event) {
      if (event.defaultPrevented || event.button !== 0) {
        return;
      }
      if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) {
        return; // 修饰键点击交给浏览器（新标签页等）
      }
      var target = event.target;
      var a = target && target.closest ? target.closest("a[href]") : null;
      if (!a) {
        return;
      }
      var raw = a.getAttribute("href");
      if (!isRootRelative(raw)) {
        return;
      }
      var next = prefixHref(raw);
      if (next === raw) {
        return;
      }
      event.preventDefault();
      location.href = next;
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
