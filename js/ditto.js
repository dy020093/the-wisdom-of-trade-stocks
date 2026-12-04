var ditto = {
    // page element ids
    content_id: "#content",
    sidebar_id: "#sidebar",
    edit_id: "#edit",
    back_to_top_id: "#back_to_top",
    loading_id: "#loading",
    error_id: "#error",

    // display elements
    sidebar: true,
    edit_button: true,
    back_to_top_button: true,
    save_progress: true, // 保存阅读进度
    search_bar: true,

    // initialize function (assigned below with run-once guard)
    run: null
};

function dittoResolveUrl(path) {
  if (!path || !ditto.base_path) {
    return path;
  }
  if (/^(https?:|file:)/.test(path)) {
    return path;
  }
  var url = new URL(path, ditto.base_path).href;
  if (ditto.content_revision && /\.md(\?|#|$)/i.test(path)) {
    var sep = url.indexOf("?") >= 0 ? "&" : "?";
    url += sep + "v=" + encodeURIComponent(ditto.content_revision);
  }
  return url;
}

function dittoGetText(url) {
  return $.ajax({
    url: url,
    dataType: "text",
    cache: false,
  });
}

function isLikelyHtmlDocument(data) {
  if (typeof data !== "string") {
    return true;
  }
  var sample = data.replace(/^\uFEFF/, "").trim().slice(0, 800);
  if (/^<!DOCTYPE/i.test(sample) || /^<html[\s>]/i.test(sample)) {
    return true;
  }
  if (/<script[\s>]/i.test(sample) && /jquery/i.test(sample)) {
    return true;
  }
  if (/id=["']content["']/i.test(sample) && /id=["']sidebar["']/i.test(sample)) {
    return true;
  }
  return false;
}

function renderMarkdownToHtml(data) {
  if (isLikelyHtmlDocument(data)) {
    return null;
  }
  var html = marked(data);
  return html.replace(/<script[\s\S]*?<\/script>/gi, "");
}

/**
 * 获取当前hash
 *
 * @param {string} hash 要解析的hash，默认取当前页面的hash，如： nav#类目 => {nav:nav, anchor:类目}
 * @description 分导航和页面锚点
 * @return {Object} {nav:导航, anchor:页面锚点}
 */
var getHash = function (hash) {
  hash = hash || window.location.hash.substr(1);

  if (!hash) {
    return {
      nav: '',
      anchor: ''
    }
  }

  hash = hash.split('#');
  var nav = hash[0];
  try {
    nav = decodeURIComponent(nav);
  } catch (e) {
    /* keep raw nav */
  }
  return {
    nav: nav,
    anchor: decodeURIComponent(hash[1] || '')
  }
};

var menu = new Array();
var dittoContentRequest = null;
var dittoLoadingTimer = null;

function normalizeNav(nav) {
  return nav || "README";
}

function getMarkdownPath(nav) {
  nav = normalizeNav(nav);
  if (nav === "README") {
    return ditto.index;
  }
  return "./" + nav + ".md";
}

function getMenuIndex(nav) {
  if (!menu.length) {
    return -1;
  }
  if (nav === "" || nav === "README") {
    return 0;
  }
  var target = "#" + nav;
  for (var i = 0; i < menu.length; i++) {
    var item = menu[i];
    if (item === target) {
      return i;
    }
    var hashPart = item.indexOf("#") >= 0 ? item.slice(item.indexOf("#")) : item;
    if (hashPart === target) {
      return i;
    }
  }
  return -1;
}

function setNavHash(menuItem) {
  if (!menuItem) {
    return;
  }
  var hashPart = menuItem.indexOf("#") >= 0 ? menuItem.slice(menuItem.indexOf("#") + 1) : menuItem;
  if (location.hash.replace(/^#/, "") !== hashPart) {
    location.hash = hashPart;
  }
}

function initialize() {
  if (window.__dittoInitialized) {
    return;
  }
  window.__dittoInitialized = true;

  // initialize sidebar and buttons
  if (ditto.sidebar) {
    init_sidebar_section();
  }

  if (ditto.back_to_top_button) {
    init_back_to_top_button();
  }

  if (ditto.edit_button) {
    init_edit_button();
  }

  init_sidebar_toggle();

  // page router
  router();
  $(window).off("hashchange.ditto").on("hashchange.ditto", router);
}

function init_sidebar_section() {
    dittoGetText(dittoResolveUrl(ditto.sidebar_file)).done(function (data) {
        var sidebarHtml = renderMarkdownToHtml(data);
        if (!sidebarHtml) {
          alert("Opps! can't find the sidebar file to display!");
          return;
        }
        $(ditto.sidebar_id).html(sidebarHtml);

        if (ditto.search_bar) {
           init_searchbar();
        }

        // 初始化内容数组
        var menuOL = $(ditto.sidebar_id + ' ol');
        menuOL.attr('start', 0);

        menu.length = 0;
        menuOL.find('li a').each(function() {
            menu.push(this.href.slice(this.href.indexOf("#")));
        });
        $('#pageup').off('click.ditto').on('click.ditto', function(e) {
            e.preventDefault();
            var idx = getMenuIndex(getHash().nav);
            if (idx > 0) {
              setNavHash(menu[idx - 1]);
            }
        });
        $('#pagedown').off('click.ditto').on('click.ditto', function(e) {
            e.preventDefault();
            var idx = getMenuIndex(getHash().nav);
            if (idx >= 0 && idx < menu.length - 1) {
              setNavHash(menu[idx + 1]);
            }
        });
        updateChapterNavButtons();
        router.loadedNav = null;
        router();
    }).fail(function() {
        alert("Opps! can't find the sidebar file to display!");
    });
}

function init_searchbar() {
  var search = '<form class="searchBox" onSubmit="return searchbar_listener()">' +
    '<input name="search" type="search">' +
    '<input type="image" class="searchButton" src="images/magnifier.jpg" alt="Search" />' +
//    '<a class="searchLink" href="#" target="_blank"><img src="images/magnifier.jpg"></a>' +
    '</form>';
  $(ditto.sidebar_id).find('h2').first().before($(search));
  // $('input.searchButton').click(searchbar_listener);
  // $('input[name=search]').keydown(searchbar_listener);
}

function searchbar_listener(event) {
    // event.preventDefault();
    var q = $('input[name=search]').val();
    if (q !== '') {
      var url = 'https://github.com/codeyu/the-wisdom-of-trade-stocks/search?utf8=✓&q=' + encodeURIComponent(q);
      window.open(url, '_blank');
      win.focus();
    }
    return false;
  /*
  if (event.which === 13) {
    var q = $('input[name=search]').val();
    if (q !== '') {
      var url = 'https://github.com/ruanyf/es6tutorial/search?utf8=✓&q=' + encodeURIComponent(q);
      location.href = url;
    }
  }
  */
}


function init_sidebar_toggle() {
  if ($("#sidebar_toggle").length) {
    return;
  }
  var $btn = $(
    '<button type="button" id="sidebar_toggle" aria-expanded="true" title="隐藏或显示左侧目录">隐藏目录</button>'
  );
  $("body").append($btn);

  function applySidebarCollapsed(collapsed) {
    $("body").toggleClass("sidebar-collapsed", collapsed);
    $btn.text(collapsed ? "显示目录" : "隐藏目录");
    $btn.attr("aria-expanded", collapsed ? "false" : "true");
  }

  if (store.enabled && store.get("sidebar-collapsed")) {
    applySidebarCollapsed(true);
  }

  $btn.off("click.ditto").on("click.ditto", function () {
    var collapsed = !$("body").hasClass("sidebar-collapsed");
    applySidebarCollapsed(collapsed);
    if (store.enabled) {
      store.set("sidebar-collapsed", collapsed);
    }
  });
}

function init_back_to_top_button() {
  $(ditto.back_to_top_id).show();
  $(ditto.back_to_top_id).off("click.ditto").on("click.ditto", goTop);
}

function goTop(e) {
  if(e) e.preventDefault();
  $('html, body').animate({
    scrollTop: 0
  }, 200);
  history.pushState(null, null, '#' + location.hash.split('#')[1]);
}

function goSection(sectionId){
  $('html, body').animate({
    scrollTop: ($('#' + sectionId).offset().top)
  }, 300);
}

function init_edit_button() {
  if (ditto.base_url === null) {
    alert("Error! You didn't set 'base_url' when calling ditto.run()!");
  } else {
    $(ditto.edit_id).show();
    $(ditto.edit_id).off("click.ditto").on("click.ditto", function() {
      var hash = location.hash.replace("#", "/");
      if (/#.*$/.test(hash)) {
        hash = hash.replace(/#.*$/, '');
      }
      if (hash === "") {
        hash = "/" + ditto.index.replace(".md", "");
      }

      window.open(ditto.base_url + hash + ".md");
      // open is better than redirecting, as the previous page history
      // with redirect is a bit messed up
    });
  }
}

function replace_symbols(text) {
  // replace symbols with underscore
  return text
    .replace(/, /g, ',')
    .replace(/[&\/\\#,.+=$~%'":*?<>{}\ \]\[]/g, "-")
    .replace(/[()]/g, '');
}

function li_create_linkage(li_tag, header_level) {
  // add custom id and class attributes
  html_safe_tag = replace_symbols(li_tag.text());
  li_tag.attr('data-src', html_safe_tag);
  li_tag.attr("class", "link");

  // add click listener - on click scroll to relevant header section
  li_tag.click(function(e) {
    e.preventDefault();
    // scroll to relevant section
    var header = $(
      ditto.content_id + " h" + header_level + "." + li_tag.attr('data-src')
    );
    $('html, body').animate({
      scrollTop: header.offset().top
    }, 200);

    // highlight the relevant section
    original_color = header.css("color");
    header.animate({ color: "#ED1C24", }, 500, function() {
      // revert back to orig color
      $(this).animate({color: original_color}, 2500);
    });
    history.pushState(null, null, '#' + location.hash.split('#')[1] + '#' + li_tag.attr('data-src'));
  });
}

function create_page_anchors() {
  // create page anchors by matching li's to headers
  // if there is a match, create click listeners
  // and scroll to relevant sections

  // go through header level 1 to 3
  for (var i = 2; i <= 4; i++) {
    // parse all headers
    var headers = [];
    $('#content h' + i).map(function() {
      var content = $(this).text();
      headers.push(content);
      $(this).addClass(replace_symbols(content));
      this.id = replace_symbols(content);
      $(this).hover(function () {
        $(this).html(content +
          ' <a href="#' + location.hash.split('#')[1] +
          '#' +
          replace_symbols(content) +
          '" class="section-link">§</a> <a href="#' +
          location.hash.split('#')[1] + '" onclick="goTop()">⇧</a>');
      }, function () {
        $(this).html(content);
      });
      $(this).on('click', 'a.section-link', function(event) {
        event.preventDefault();
        history.pushState(null, null, '#' + location.hash.split('#')[1] + '#' + replace_symbols(content));
        goSection(replace_symbols(content));
      });
    });

    if ((i === 2) && headers.length !== 0) {
      var ul_tag = $('<ol></ol>')
        .insertAfter('#content h1')
        .addClass('content-toc')
        .attr('id', 'content-toc');
      for (var j = 0; j < headers.length; j++) {
        var li_tag = $('<li></li>').html('<a href="#' + location.hash.split('#')[1] + '#' + headers[j] + '">' + headers[j] + '</a>');
        ul_tag.append(li_tag);
        li_create_linkage(li_tag, i);
      }
    }
  }
}

function normalize_paths() {
  $(ditto.content_id + " img").each(function() {
    var src = $(this).attr("src");
    if (!src || /^https?:\/\//i.test(src)) {
      return;
    }
    src = src.replace(/^\.\//, "");
    while (src.indexOf("../") === 0) {
      src = src.slice(3);
    }
    var nav = getHash().nav || "";
    var navDir = nav.indexOf("/") >= 0 ? nav.replace(/\/[^/]+$/, "") : "";
    var relative = navDir ? navDir + "/" + src : src;
    var base = ditto.base_path || new URL("./", location.href).href;
    $(this).attr("src", new URL(relative, base).href);
  });
}

function show_error() {
  console.log("SHOW ERORR!");
  $(ditto.error_id).show();
}

function show_loading() {
  if (dittoLoadingTimer) {
    clearInterval(dittoLoadingTimer);
    dittoLoadingTimer = null;
  }
  $(ditto.loading_id).show();
  $(ditto.content_id).html('');  // clear content

  // infinite loop until clearInterval() is called on loading
  dittoLoadingTimer = setInterval(function() {
    $(ditto.loading_id).fadeIn(1000).fadeOut(1000);
  }, 2000);

  return dittoLoadingTimer;
}

function updateChapterNavButtons() {
  if (!menu.length) {
    return;
  }
  var idx = getMenuIndex(getHash().nav);
  if (idx < 0) {
    idx = 0;
  }
  $('#pageup').css('display', idx > 0 ? 'inline-block' : 'none');
  $('#pagedown').css('display', idx >= 0 && idx < menu.length - 1 ? 'inline-block' : 'none');
}

function scrollToSection(sectionId) {
  if (!sectionId) {
    return;
  }
  var $target = $('#' + decodeURI(sectionId));
  if ($target.length) {
    $('html, body').animate({
      scrollTop: $target.offset().top
    }, 300);
  }
}

function router() {
  var nav = getHash().nav;
  var normalizedNav = normalizeNav(nav);
  var hashArr = location.hash.split('#');
  var sectionId;
  if (hashArr.length > 2 && !(/^comment-/.test(hashArr[2]))) {
    sectionId = hashArr[2];
  }

  var navKey = normalizedNav;
  if (router.loadedNav === navKey && $(ditto.content_id).children().length) {
    scrollToSection(sectionId);
    updateChapterNavButtons();
    return;
  }

  if (ditto.save_progress && store.get('menu-progress') !== location.hash) {
    store.set('menu-progress', location.hash);
    store.set('page-progress', 0);
  }

  var path = getMarkdownPath(nav);
  var requestUrl = dittoResolveUrl(path);

  // 取消scroll事件的监听函数
  // 防止改变下面的变量perc的值
  $(window).off('scroll');

  if (dittoContentRequest) {
    dittoContentRequest.abort();
    dittoContentRequest = null;
  }

  // otherwise get the markdown and render it
  var loading = show_loading();
  dittoContentRequest = dittoGetText(requestUrl).done(function(data) {
    if (normalizeNav(getHash().nav) !== normalizedNav) {
      return;
    }
    var contentHtml = renderMarkdownToHtml(data);
    if (!contentHtml) {
      router.loadedNav = null;
      show_error();
      return;
    }
    router.loadedNav = normalizedNav;
    $(ditto.error_id).hide();
    $(ditto.content_id).html(contentHtml);
    if ($(ditto.content_id + " h1").text() === ditto.document_title) {
      document.title = ditto.document_title;
    } else {
      document.title = $(ditto.content_id + " h1").text() + " - " + ditto.document_title;
    }
    normalize_paths();
    create_page_anchors();

    // 完成代码高亮
    $('#content code').map(function() {
      Prism.highlightElement(this);
    });

    var perc = ditto.save_progress ? store.get('page-progress') || 0 : 0;

    if (sectionId) {
      scrollToSection(sectionId);
    } else {
      if (location.hash !== '' || Boolean(perc)) {
        if (!Boolean(perc)) {
          $('html, body').animate({
            scrollTop: ($('#content').offset().top + 10)
          }, 300);
          $('html, body').animate({
            scrollTop: ($('#content').offset().top)
          }, 300);
        } else {
          $('html, body').animate({
            scrollTop: ($('body').height()-$(window).height())*perc
          }, 200);
        }
      }
    }
    updateChapterNavButtons();

    (function() {
      var $w = $(window);
      var $prog2 = $('.progress-indicator-2');
      var wh = $w.height();
      var h = $('body').height();
      var sHeight = h - wh;
      var lastProgressSave = 0;
      $w.on('scroll', function() {
        window.requestAnimationFrame(function(){
          var perc = Math.max(0, Math.min(1, $w.scrollTop() / sHeight));
          updateProgress(perc);
        });
      });

      function updateProgress(perc) {
        $prog2.css({width: perc * 100 + '%'});
        if (!ditto.save_progress) {
          return;
        }
        var now = Date.now();
        if (now - lastProgressSave > 500) {
          store.set('page-progress', perc);
          lastProgressSave = now;
        }
      }

    }());

  }).fail(function(_xhr, status) {
    if (status === 'abort') {
      return;
    }
    router.loadedNav = null;
    show_error();
  }).always(function() {
    if (loading === dittoLoadingTimer) {
      clearInterval(loading);
      dittoLoadingTimer = null;
    }
    $(ditto.loading_id).hide();
    dittoContentRequest = null;
  });
}

ditto.run = initialize;
