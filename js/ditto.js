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
  init_reader_notes();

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
  var searchIcon = (window.PAGES_SITE_BASE || "./") + "images/magnifier.jpg";
  var search = '<form class="searchBox" onSubmit="return searchbar_listener()">' +
    '<input name="search" type="search">' +
    '<input type="image" class="searchButton" src="' + searchIcon + '" alt="Search" />' +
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
      var url = 'https://github.com/dy020093/the-wisdom-of-trade-stocks/search?utf8=✓&q=' + encodeURIComponent(q);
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
        var $heading = $(this);
        if ($heading.find("a.section-link").length) {
          return;
        }
        var anchor = replace_symbols(content);
        var nav = location.hash.split("#")[1] || "";
        $heading.append(
          '<span class="section-anchor-tools"> <a href="#' + nav +
          "#" + anchor + '" class="section-link">§</a> <a href="#' +
          nav + '" class="section-top" onclick="goTop()">⇧</a></span>'
        );
      }, function () {
        $(this).find("span.section-anchor-tools").remove();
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
  closeReaderNoteFloaters();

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

    restoreReaderNotes();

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

var readerNoteDraft = null;
var readerNoteEditingId = null;
var readerNotesMemory = [];
var readerNoteIgnoreScroll = false;

function readerNotesPageKey() {
  return location.pathname + "::" + normalizeNav(getHash().nav);
}

function loadReaderNotes() {
  if (typeof store !== "undefined" && store.enabled) {
    var data = store.get("reader-notes");
    if (Array.isArray(data)) {
      return data.slice();
    }
    return [];
  }
  return readerNotesMemory.slice();
}

function saveReaderNotes(list) {
  readerNotesMemory = list.slice();
  if (typeof store !== "undefined" && store.enabled) {
    try {
      store.set("reader-notes", list);
    } catch (err) {
      window.alert("备注太多，浏览器无法继续保存。");
    }
  }
}

function notesForCurrentPage() {
  var page = readerNotesPageKey();
  return loadReaderNotes().filter(function (item) {
    return item && item.page === page;
  });
}

function findReaderNote(id) {
  var all = loadReaderNotes();
  for (var i = 0; i < all.length; i++) {
    if (all[i] && all[i].id === id) {
      return all[i];
    }
  }
  return null;
}

function buildTextIndex(root) {
  var walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, null, false);
  var text = "";
  var spans = [];
  var node = walker.nextNode();
  while (node) {
    var value = node.nodeValue || "";
    var parent = node.parentNode;
    if (value && parent && parent.nodeName !== "SCRIPT" && parent.nodeName !== "STYLE") {
      var skip = false;
      if (parent.closest) {
        skip = !!(parent.closest(".section-anchor-tools") || parent.closest(".reader-note-ui"));
      }
      if (!skip) {
        spans.push({
          node: node,
          start: text.length,
          end: text.length + value.length
        });
        text += value;
      }
    }
    node = walker.nextNode();
  }
  return { text: text, spans: spans };
}

function flatOffset(index, container, offset) {
  if (!container) {
    return -1;
  }
  if (container.nodeType === 3) {
    for (var i = 0; i < index.spans.length; i++) {
      if (index.spans[i].node === container) {
        return index.spans[i].start + offset;
      }
    }
    return -1;
  }
  if (container.nodeType !== 1) {
    return -1;
  }
  var child = container.childNodes[offset];
  var k;
  if (!child) {
    var end = -1;
    for (k = 0; k < index.spans.length; k++) {
      if (container.contains(index.spans[k].node)) {
        end = index.spans[k].end;
      }
    }
    return end;
  }
  for (k = 0; k < index.spans.length; k++) {
    var indexed = index.spans[k].node;
    if (indexed === child || (child.nodeType === 1 && child.contains(indexed))) {
      return index.spans[k].start;
    }
  }
  for (k = 0; k < index.spans.length; k++) {
    if (child.compareDocumentPosition(index.spans[k].node) & Node.DOCUMENT_POSITION_FOLLOWING) {
      return index.spans[k].start;
    }
  }
  return index.text.length;
}

function closestReaderMark(node) {
  var el = node && node.nodeType === 3 ? node.parentNode : node;
  while (el && el.nodeType === 1) {
    if (el.classList && el.classList.contains("reader-hl")) {
      return el;
    }
    el = el.parentNode;
  }
  return null;
}

function locateQuoteCandidates(full, ann) {
  var quote = ann && ann.quote;
  if (!quote) {
    return [];
  }
  var found = [];
  var from = 0;
  while (from <= full.length) {
    var at = full.indexOf(quote, from);
    if (at < 0) {
      break;
    }
    var score = 0;
    if (ann.prefix) {
      var pre = full.slice(Math.max(0, at - ann.prefix.length), at);
      if (pre === ann.prefix) {
        score += 2;
      } else if (pre && ann.prefix.slice(-8) === pre.slice(-8)) {
        score += 1;
      }
    }
    if (ann.suffix) {
      var suf = full.slice(at + quote.length, at + quote.length + ann.suffix.length);
      if (suf === ann.suffix) {
        score += 2;
      }
    }
    found.push({ at: at, score: score });
    from = at + Math.max(quote.length, 1);
  }
  found.sort(function (a, b) {
    return b.score - a.score;
  });
  return found;
}

function rangeHitsMark(root, start, end) {
  var index = buildTextIndex(root);
  for (var i = 0; i < index.spans.length; i++) {
    var span = index.spans[i];
    if (span.end <= start || span.start >= end) {
      continue;
    }
    if (closestReaderMark(span.node)) {
      return true;
    }
  }
  return false;
}

function wrapTextSlice(node, from, to, id, hasNote) {
  var text = node.nodeValue || "";
  var before = text.slice(0, from);
  var mid = text.slice(from, to);
  var after = text.slice(to);
  if (!mid) {
    return;
  }
  var mark = document.createElement("mark");
  mark.className = hasNote ? "reader-hl has-note" : "reader-hl";
  mark.setAttribute("data-note-id", id);
  mark.setAttribute("tabindex", "0");
  mark.title = hasNote ? "点击查看或修改备注" : "点击写备注";
  mark.appendChild(document.createTextNode(mid));
  var parent = node.parentNode;
  if (before) {
    parent.insertBefore(document.createTextNode(before), node);
  }
  parent.insertBefore(mark, node);
  if (after) {
    parent.insertBefore(document.createTextNode(after), node);
  }
  parent.removeChild(node);
}

function wrapFlat(root, start, end, id, hasNote) {
  var index = buildTextIndex(root);
  var pieces = [];
  for (var i = 0; i < index.spans.length; i++) {
    var span = index.spans[i];
    var from = Math.max(start, span.start);
    var to = Math.min(end, span.end);
    if (from < to) {
      pieces.push({
        node: span.node,
        from: from - span.start,
        to: to - span.start
      });
    }
  }
  for (var j = pieces.length - 1; j >= 0; j--) {
    wrapTextSlice(pieces[j].node, pieces[j].from, pieces[j].to, id, hasNote);
  }
  return pieces.length > 0;
}

function applyNoteMark(root, ann) {
  if (!root || !ann || !ann.quote) {
    return false;
  }
  if (root.querySelector('mark.reader-hl[data-note-id="' + ann.id + '"]')) {
    return true;
  }
  var index = buildTextIndex(root);
  var candidates = locateQuoteCandidates(index.text, ann);
  for (var i = 0; i < candidates.length; i++) {
    var at = candidates[i].at;
    var end = at + ann.quote.length;
    if (!rangeHitsMark(root, at, end)) {
      return wrapFlat(root, at, end, ann.id, !!ann.note);
    }
  }
  return false;
}

function unwrapNoteMarks(id) {
  var root = document.querySelector(ditto.content_id);
  if (!root) {
    return;
  }
  var marks = root.querySelectorAll('mark.reader-hl[data-note-id="' + id + '"]');
  var parents = [];
  for (var i = 0; i < marks.length; i++) {
    var mark = marks[i];
    var parent = mark.parentNode;
    while (mark.firstChild) {
      parent.insertBefore(mark.firstChild, mark);
    }
    parent.removeChild(mark);
    parents.push(parent);
  }
  for (var j = 0; j < parents.length; j++) {
    if (parents[j].normalize) {
      parents[j].normalize();
    }
  }
}

function syncMarkNoteState(id, note) {
  var root = document.querySelector(ditto.content_id);
  if (!root) {
    return;
  }
  var marks = root.querySelectorAll('mark.reader-hl[data-note-id="' + id + '"]');
  for (var i = 0; i < marks.length; i++) {
    marks[i].classList.toggle("has-note", !!note);
    marks[i].title = note || "点击写备注";
  }
}

function captureReaderSelection() {
  var sel = window.getSelection();
  if (!sel || sel.rangeCount === 0 || sel.isCollapsed) {
    return null;
  }
  var range = sel.getRangeAt(0);
  var root = document.querySelector(ditto.content_id);
  if (!root || !root.contains(range.commonAncestorContainer)) {
    return null;
  }
  if ($(range.commonAncestorContainer).closest(".reader-note-ui, .section-anchor-tools").length) {
    return null;
  }
  var index = buildTextIndex(root);
  var start = flatOffset(index, range.startContainer, range.startOffset);
  var end = flatOffset(index, range.endContainer, range.endOffset);
  if (start < 0 || end < 0 || end <= start) {
    return null;
  }
  var quote = index.text.slice(start, end);
  if (!quote.replace(/\s/g, "").length || quote.length > 1500) {
    return null;
  }
  var overlapId = null;
  for (var i = 0; i < index.spans.length; i++) {
    var span = index.spans[i];
    if (span.end <= start || span.start >= end) {
      continue;
    }
    var mark = closestReaderMark(span.node);
    if (mark) {
      overlapId = mark.getAttribute("data-note-id");
      break;
    }
  }
  var rects = range.getClientRects();
  var rect = rects.length ? rects[rects.length - 1] : range.getBoundingClientRect();
  return {
    quote: quote,
    prefix: index.text.slice(Math.max(0, start - 32), start),
    suffix: index.text.slice(end, Math.min(index.text.length, end + 32)),
    overlapId: overlapId,
    rect: rect
  };
}

function placeReaderFloat($el, rect) {
  var width = $el.outerWidth();
  var height = $el.outerHeight();
  var top = rect.top - height - 8;
  if (top < 8) {
    top = rect.bottom + 8;
  }
  if (top + height > window.innerHeight - 8) {
    top = Math.max(8, window.innerHeight - height - 8);
  }
  var left = rect.left + (rect.width || 0) / 2 - width / 2;
  if (left < 8) {
    left = 8;
  }
  if (left + width > window.innerWidth - 8) {
    left = Math.max(8, window.innerWidth - width - 8);
  }
  $el.css({ top: top + "px", left: left + "px" });
}

function hideReaderNoteBar() {
  readerNoteDraft = null;
  $("#reader_note_bar").hide();
}

function hideReaderNotePop() {
  readerNoteEditingId = null;
  $("#reader_note_pop").hide();
}

function hideReaderNotesPanel() {
  $("#reader_notes_panel").hide();
}

function closeReaderNoteFloaters() {
  hideReaderNoteBar();
  hideReaderNotePop();
}

function updateReaderNotesButton() {
  var $btn = $("#reader_notes_btn");
  if (!$btn.length) {
    return;
  }
  var count = notesForCurrentPage().length;
  $btn.text(count ? "备注 (" + count + ")" : "备注");
}

function renderReaderNotesList() {
  var $list = $("#reader_notes_list");
  if (!$list.length) {
    return;
  }
  $list.empty();
  var notes = notesForCurrentPage().slice().sort(function (a, b) {
    return (b.created || 0) - (a.created || 0);
  });
  if (!notes.length) {
    $list.append(
      $("<div class='reader-notes-empty'></div>").text("选中正文后点「划线」或「备注」。划线会留在原文上，备注写在划线里，只保存在这台浏览器。")
    );
    return;
  }
  for (var i = 0; i < notes.length; i++) {
    var ann = notes[i];
    var $item = $("<button type='button' class='reader-notes-item'></button>");
    $item.attr("data-note-id", ann.id);
    $item.append($("<span class='reader-notes-quote'></span>").text(ann.quote));
    if (ann.note) {
      $item.append($("<span class='reader-notes-text'></span>").text(ann.note));
    } else {
      $item.append($("<span class='reader-notes-text is-empty'></span>").text("未写备注"));
    }
    if (!document.querySelector(ditto.content_id + ' mark.reader-hl[data-note-id="' + ann.id + '"]')) {
      $item.append($("<span class='reader-notes-missing'></span>").text("原文已变化，划线未能对齐"));
    }
    $list.append($item);
  }
}

function refreshReaderNotesPanel() {
  updateReaderNotesButton();
  if ($("#reader_notes_panel").is(":visible")) {
    renderReaderNotesList();
  }
}

function showReaderNotesPanel() {
  renderReaderNotesList();
  $("#reader_notes_panel").show();
}

function showReaderNoteBar(draft) {
  if ($("#reader_note_pop").is(":visible")) {
    return;
  }
  readerNoteDraft = draft;
  var $bar = $("#reader_note_bar");
  if (draft.overlapId) {
    $bar.find('[data-act="mark"]').hide();
    $bar.find('[data-act="note"]').text("编辑备注");
  } else {
    $bar.find('[data-act="mark"]').show();
    $bar.find('[data-act="note"]').text("备注");
  }
  $bar.css("display", "inline-block");
  placeReaderFloat($bar, draft.rect);
}

function openReaderNoteEditor(id, rect) {
  var ann = findReaderNote(id);
  if (!ann) {
    return;
  }
  readerNoteEditingId = id;
  hideReaderNoteBar();
  var $pop = $("#reader_note_pop");
  $pop.find(".reader-note-quote").text(ann.quote);
  $pop.find("textarea").val(ann.note || "");
  $pop.css("display", "block");
  if (!rect) {
    rect = {
      top: 120,
      bottom: 148,
      left: Math.max(16, window.innerWidth - 320),
      width: 40,
      height: 20
    };
  }
  placeReaderFloat($pop, rect);
  window.setTimeout(function () {
    $pop.find("textarea").focus();
  }, 0);
}

function addReaderNote(draft, openEditor) {
  if (!draft) {
    return;
  }
  if (draft.overlapId) {
    openReaderNoteEditor(draft.overlapId, draft.rect);
    return;
  }
  var ann = {
    id: "n" + Date.now().toString(36) + Math.random().toString(36).slice(2, 7),
    page: readerNotesPageKey(),
    quote: draft.quote,
    prefix: draft.prefix,
    suffix: draft.suffix,
    note: "",
    created: Date.now()
  };
  var all = loadReaderNotes();
  all.push(ann);
  saveReaderNotes(all);
  var root = document.querySelector(ditto.content_id);
  applyNoteMark(root, ann);
  if (window.getSelection) {
    var sel = window.getSelection();
    if (sel && sel.removeAllRanges) {
      sel.removeAllRanges();
    }
  }
  hideReaderNoteBar();
  refreshReaderNotesPanel();
  if (openEditor) {
    var el = root.querySelector('mark.reader-hl[data-note-id="' + ann.id + '"]');
    openReaderNoteEditor(ann.id, el ? el.getBoundingClientRect() : draft.rect);
  }
}

function saveOpenReaderNote() {
  if (!readerNoteEditingId) {
    return;
  }
  var text = $("#reader_note_pop textarea").val().replace(/^\s+|\s+$/g, "");
  var id = readerNoteEditingId;
  var all = loadReaderNotes();
  for (var i = 0; i < all.length; i++) {
    if (all[i] && all[i].id === id) {
      all[i].note = text;
      all[i].updated = Date.now();
    }
  }
  saveReaderNotes(all);
  syncMarkNoteState(id, text);
  hideReaderNotePop();
  refreshReaderNotesPanel();
}

function deleteOpenReaderNote() {
  if (!readerNoteEditingId) {
    return;
  }
  var id = readerNoteEditingId;
  var all = loadReaderNotes().filter(function (item) {
    return item && item.id !== id;
  });
  saveReaderNotes(all);
  unwrapNoteMarks(id);
  hideReaderNotePop();
  refreshReaderNotesPanel();
}

function restoreReaderNotes() {
  var root = document.querySelector(ditto.content_id);
  if (!root) {
    return;
  }
  var notes = notesForCurrentPage();
  for (var i = 0; i < notes.length; i++) {
    applyNoteMark(root, notes[i]);
  }
  refreshReaderNotesPanel();
}

function focusReaderMark(id) {
  var el = document.querySelector(ditto.content_id + ' mark.reader-hl[data-note-id="' + id + '"]');
  if (!el) {
    openReaderNoteEditor(id, null);
    return;
  }
  var done = false;
  readerNoteIgnoreScroll = true;
  $("html, body").stop().animate({ scrollTop: $(el).offset().top - 80 }, 200, function () {
    if (done) {
      return;
    }
    done = true;
    el.classList.add("is-active");
    window.setTimeout(function () {
      el.classList.remove("is-active");
    }, 1200);
    openReaderNoteEditor(id, el.getBoundingClientRect());
    window.setTimeout(function () {
      readerNoteIgnoreScroll = false;
    }, 80);
  });
}

function init_reader_notes() {
  if ($("#reader_note_bar").length) {
    return;
  }
  var $bar = $(
    '<div id="reader_note_bar" class="reader-note-ui">' +
      '<button type="button" data-act="mark">划线</button>' +
      '<button type="button" data-act="note">备注</button>' +
    "</div>"
  );
  var $pop = $(
    '<div id="reader_note_pop" class="reader-note-ui">' +
      '<div class="reader-note-quote"></div>' +
      '<textarea rows="4" placeholder="写下备注"></textarea>' +
      '<div class="reader-note-actions">' +
        '<button type="button" data-act="save">保存</button>' +
        '<button type="button" data-act="delete">删除</button>' +
        '<button type="button" data-act="close">关闭</button>' +
      "</div>" +
    "</div>"
  );
  var $btn = $('<button type="button" id="reader_notes_btn">备注</button>');
  var $panel = $(
    '<div id="reader_notes_panel" class="reader-note-ui">' +
      '<div class="reader-notes-head">本页备注</div>' +
      '<div id="reader_notes_list"></div>' +
    "</div>"
  );
  $("body").append($bar, $pop, $btn, $panel);

  $bar.on("mousedown", function (event) {
    event.preventDefault();
  });
  $bar.on("click", "button", function () {
    var act = $(this).attr("data-act");
    var draft = readerNoteDraft;
    if (!draft) {
      return;
    }
    if (draft.overlapId) {
      openReaderNoteEditor(draft.overlapId, draft.rect);
      return;
    }
    addReaderNote(draft, act === "note");
  });

  $pop.on("click", "button", function () {
    var act = $(this).attr("data-act");
    if (act === "save") {
      saveOpenReaderNote();
    } else if (act === "delete") {
      deleteOpenReaderNote();
    } else {
      hideReaderNotePop();
    }
  });
  $pop.on("keydown", "textarea", function (event) {
    if ((event.ctrlKey || event.metaKey) && (event.key === "Enter" || event.keyCode === 13)) {
      event.preventDefault();
      saveOpenReaderNote();
    }
  });

  $btn.on("click", function () {
    if ($("#reader_notes_panel").is(":visible")) {
      hideReaderNotesPanel();
    } else {
      showReaderNotesPanel();
    }
  });
  $("#reader_notes_list").on("click", ".reader-notes-item", function () {
    focusReaderMark($(this).attr("data-note-id"));
  });

  $(ditto.content_id).on("click", "mark.reader-hl", function (event) {
    event.preventDefault();
    event.stopPropagation();
    openReaderNoteEditor($(this).attr("data-note-id"), this.getBoundingClientRect());
  });
  $(ditto.content_id).on("keydown", "mark.reader-hl", function (event) {
    if (event.key === "Enter" || event.keyCode === 13 || event.key === " " || event.keyCode === 32) {
      event.preventDefault();
      openReaderNoteEditor($(this).attr("data-note-id"), this.getBoundingClientRect());
    }
  });

  $(document).on("mouseup.readerNotes", function (event) {
    if ($(event.target).closest(".reader-note-ui, #reader_notes_btn").length) {
      return;
    }
    window.setTimeout(function () {
      if ($("#reader_note_pop").is(":visible")) {
        return;
      }
      var draft = captureReaderSelection();
      if (draft) {
        showReaderNoteBar(draft);
      } else {
        hideReaderNoteBar();
      }
    }, 0);
  });
  $(document).on("touchend.readerNotes", function (event) {
    if ($(event.target).closest(".reader-note-ui, #reader_notes_btn").length) {
      return;
    }
    window.setTimeout(function () {
      if ($("#reader_note_pop").is(":visible")) {
        return;
      }
      var draft = captureReaderSelection();
      if (draft) {
        showReaderNoteBar(draft);
      }
    }, 280);
  });
  $(document).on("keyup.readerNotes", function (event) {
    if ($(event.target).closest("textarea, input, .reader-note-ui").length) {
      return;
    }
    if (!event.shiftKey && event.key !== "Shift" && event.keyCode !== 16) {
      return;
    }
    window.setTimeout(function () {
      var draft = captureReaderSelection();
      if (draft) {
        showReaderNoteBar(draft);
      }
    }, 0);
  });
  $(document).on("mousedown.readerNotes", function (event) {
    var $target = $(event.target);
    if ($target.closest("#reader_note_pop, #reader_note_bar, mark.reader-hl").length) {
      return;
    }
    hideReaderNotePop();
    if (!$target.closest("#reader_notes_panel, #reader_notes_btn").length) {
      hideReaderNotesPanel();
    }
  });
  $(document).on("keydown.readerNotes", function (event) {
    if (event.key === "Escape" || event.keyCode === 27) {
      hideReaderNoteBar();
      hideReaderNotePop();
      hideReaderNotesPanel();
    }
  });
  $(window).on("scroll.readerNotes", function () {
    hideReaderNoteBar();
    if (!readerNoteIgnoreScroll) {
      hideReaderNotePop();
    }
  });

  updateReaderNotesButton();
}
