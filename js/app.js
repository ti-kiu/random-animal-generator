(function () {
  "use strict";

  var PUBLIC_ORIGIN = "https://randomanimalgenerator.one";
  var LIBRARY_URL = "/data/animals.json";
  var FILTER_PAGES = {
    all: "/",
    mammals: "/mammals/",
    birds: "/birds/",
    ocean: "/ocean/",
    reptiles: "/reptiles/",
    extinct: "/extinct/"
  };
  var SAVE_KEY = "rag-saved-animals-v1";
  var FILTERS = ["all", "mammals", "birds", "ocean", "reptiles", "extinct"];

  var library = [];
  var current = null;
  var currentFilter = "all";
  var currentView = "card";
  var emptyMode = false;
  var wheelHintShown = false;

  var plate = document.getElementById("result-plate");
  var frame = document.getElementById("result-image-frame");
  var img = document.getElementById("result-art");
  var nameEl = document.getElementById("result-name");
  var factEl = document.getElementById("result-fact");
  var creditEl = document.getElementById("result-credit");
  var actionsEl = document.getElementById("result-actions");
  var statusRoot = document.getElementById("result-status");
  var generateBtn = document.getElementById("btn-generate");
  var rerollBtn = document.getElementById("btn-reroll");
  var saveBtn = document.getElementById("btn-save");
  var shareBtn = document.getElementById("btn-share");
  var tool = document.getElementById("tool");

  function $(sel, root) { return (root || document).querySelector(sel); }

  function assetUrl(path) {
    if (!path) return "";
    var value = String(path);
    if (value.charAt(0) === "/" || value.indexOf("https://") === 0 || value.indexOf("http://") === 0) {
      return value;
    }
    return "/" + value.replace(/^\.\//, "");
  }

  function pageDefaultView() {
    var body = document.body;
    if (body && body.getAttribute("data-default-view") === "wheel") return "wheel";
    return "card";
  }

  function locksPath() {
    var body = document.body;
    return !!(body && body.getAttribute("data-lock-path") === "true");
  }

  function escapeHtml(str) {
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function escapeAttr(str) {
    return escapeHtml(str).replace(/'/g, "&#39;");
  }

  function normalizeFilter(value) {
    if (!value || value === "all") return "all";
    return FILTERS.indexOf(value) >= 0 ? value : "all";
  }

  function normalizeView(value) {
    return value === "wheel" ? "wheel" : "card";
  }

  function inFilter(animal, filter) {
    if (!animal) return false;
    if (!filter || filter === "all") return true;
    return animal.category === filter;
  }

  function pool(filter) {
    return library.filter(function (a) { return inFilter(a, filter); });
  }

  function getDefault() {
    return library.find(function (a) { return a.isDefault; }) ||
      library.find(function (a) { return a.slug === "red-fox"; }) ||
      library[0] || null;
  }

  function pickRandom(filter, avoidSlug) {
    var list = pool(filter);
    if (!list.length) return null;
    if (list.length === 1) return list[0];
    var choices = avoidSlug ? list.filter(function (a) { return a.slug !== avoidSlug; }) : list;
    if (!choices.length) choices = list;
    return choices[Math.floor(Math.random() * choices.length)];
  }

  function pageDefaultFilter() {
    var body = document.body;
    var value = body && body.getAttribute("data-default-filter");
    if (!value || value === "all" || FILTERS.indexOf(value) < 0) return "";
    return value;
  }

  function shareUrlFor(animal, filter) {
    var locked = pageDefaultFilter();
    // A category page shares that page plus the animal. It does not add ?filter=.
    if (locked) {
      var url = new URL("/" + locked + "/", PUBLIC_ORIGIN);
      if (animal) url.searchParams.set("animal", animal.slug);
      return url.toString();
    }
    var url = new URL("/", PUBLIC_ORIGIN);
    if (animal) url.searchParams.set("animal", animal.slug);
    if (filter && filter !== "all") url.searchParams.set("filter", filter);
    return url.toString();
  }

  function pathForState(opts) {
    var params = new URLSearchParams();
    var animal = opts.animal;
    var filter = opts.filter;
    var view = opts.view;
    var includeAnimal = opts.includeAnimal;
    if (includeAnimal && animal) params.set("animal", animal.slug);
    if (filter && filter !== "all") params.set("filter", filter);
    if (view && view !== "card") params.set("view", view);
    var qs = params.toString();
    return qs ? ("/?" + qs) : "/";
  }

  function replaceURL(includeAnimal) {
    if (locksPath()) {
      syncChromeHrefs();
      return;
    }
    var path = pathForState({
      animal: current,
      filter: currentFilter,
      view: currentView,
      includeAnimal: includeAnimal
    });
    if (path !== location.pathname + location.search) {
      history.replaceState({ rag: true }, "", path);
    }
    syncChromeHrefs();
  }

  function pushURL(includeAnimal) {
    if (locksPath()) {
      syncChromeHrefs();
      return;
    }
    var path = pathForState({
      animal: current,
      filter: currentFilter,
      view: currentView,
      includeAnimal: includeAnimal
    });
    if (path !== location.pathname + location.search) {
      history.pushState({ rag: true }, "", path);
    }
    syncChromeHrefs();
  }

  function syncChromeHrefs() {
    document.querySelectorAll(".chip[data-filter]").forEach(function (chip) {
      var filter = chip.getAttribute("data-filter") || "all";
      chip.setAttribute("href", FILTER_PAGES[filter] || "/");
    });
    var card = document.getElementById("view-card");
    var wheel = document.getElementById("view-wheel");
    if (card) card.setAttribute("href", "/");
    if (wheel) wheel.setAttribute("href", "/wheel/");
  }

  function setFilterUI(filter) {
    document.querySelectorAll(".chip[data-filter]").forEach(function (chip) {
      var on = chip.getAttribute("data-filter") === filter;
      chip.classList.toggle("is-selected", on);
      chip.setAttribute("aria-checked", on ? "true" : "false");
      if (on) chip.setAttribute("aria-current", "true");
      else chip.removeAttribute("aria-current");
    });
  }

  function setViewUI(view) {
    document.body.classList.toggle("view-card", view === "card");
    document.body.classList.toggle("view-wheel", view === "wheel");
    var card = document.getElementById("view-card");
    var wheel = document.getElementById("view-wheel");
    if (card) {
      card.setAttribute("aria-checked", view === "card" ? "true" : "false");
      if (view === "card") card.setAttribute("aria-current", "true");
      else card.removeAttribute("aria-current");
    }
    if (wheel) {
      wheel.setAttribute("aria-checked", view === "wheel" ? "true" : "false");
      if (view === "wheel") wheel.setAttribute("aria-current", "true");
      else wheel.removeAttribute("aria-current");
    }
  }

  function clearStatus() {
    if (statusRoot) statusRoot.innerHTML = "";
  }

  function showStatus(kind, text, extra) {
    if (!statusRoot) return;
    statusRoot.innerHTML = "";
    var p = document.createElement("p");
    p.className = "status" + (kind ? " is-" + kind : "");
    p.setAttribute("aria-live", "polite");
    p.textContent = text;
    statusRoot.appendChild(p);
    if (extra) {
      extra.forEach(function (node) { statusRoot.appendChild(node); });
    }
  }

  function factHTML(animal) {
    var fact = animal.fact_text || "";
    var html = escapeHtml(fact);
    if (animal.fact_source_url) {
      html += ' <a class="fact-source" href="' + escapeAttr(animal.fact_source_url) + '">Source</a>';
    }
    return html;
  }

  function creditHTML(animal) {
    var c = animal.credit || {};
    var author = (c.author || "").trim();
    var license = (c.license || "").trim();
    var filePage = c.filePage || "";
    function linked(text) {
      if (filePage) {
        return '<a href="' + escapeAttr(filePage) + '">' + escapeHtml(text) + "</a>";
      }
      return escapeHtml(text);
    }
    // Missing author or licence must fail the deploy assertion, not be filled in here.
    if (!author || !license) {
      return filePage
        ? 'Photo: <a href="' + escapeAttr(filePage) + '">Wikimedia Commons</a>'
        : "Photo: Wikimedia Commons";
    }
    return "Photo: " + linked(author) + " / " + linked(license) + " (Wikimedia Commons)";
  }

  function setGenerateEnabled(on) {
    if (generateBtn) generateBtn.disabled = !on;
    if (rerollBtn) rerollBtn.disabled = !on;
  }

  function restoreActions() {
    if (!actionsEl) return;
    actionsEl.hidden = false;
    actionsEl.innerHTML =
      '<button class="cta-reroll" id="btn-reroll" type="button">Re-roll</button>' +
      '<button class="cta-save" id="btn-save" type="button">Save</button>' +
      '<button class="cta-share" id="btn-share" type="button">Share</button>';
    rerollBtn = document.getElementById("btn-reroll");
    saveBtn = document.getElementById("btn-save");
    shareBtn = document.getElementById("btn-share");
    if (rerollBtn) rerollBtn.addEventListener("click", function () { generate(); });
    if (saveBtn) saveBtn.addEventListener("click", saveCurrent);
    if (shareBtn) shareBtn.addEventListener("click", shareCurrent);
  }

  function showEmpty() {
    emptyMode = true;
    current = null;
    setGenerateEnabled(false);
    plate.classList.remove("is-updating");
    nameEl.hidden = true;
    factEl.hidden = true;
    creditEl.hidden = true;
    actionsEl.hidden = true;
    clearStatus();
    frame.innerHTML = '<div class="empty-filter"><p>No animals in this group yet. Choose All or another filter.</p></div>';
    img = null;
  }

  function showAnimal(animal, opts) {
    opts = opts || {};
    if (!animal) {
      showEmpty();
      return;
    }
    emptyMode = false;
    setGenerateEnabled(true);
    current = animal;
    nameEl.hidden = false;
    factEl.hidden = false;
    creditEl.hidden = false;
    restoreActions();

    nameEl.textContent = animal.name;
    factEl.innerHTML = factHTML(animal);
    creditEl.innerHTML = creditHTML(animal);

    if (opts.invalid) {
      showStatus("error", "We couldn't find that animal. Here's a new one.");
    } else if (!opts.keepStatus) {
      clearStatus();
    }

    var src = assetUrl(animal.image);
    var existing = frame.querySelector("img.result-art");
    if (opts.reuseImage && existing && existing.getAttribute("src") === src && existing.naturalWidth) {
      img = existing;
      return;
    }
    frame.innerHTML = '<div class="image-loading">Loading picture…</div>';
    if (!opts.keepStatus && !opts.invalid) {
      showStatus("transient", "Loading picture…");
    }
    var next = document.createElement("img");
    img = next;
    next.className = "result-art";
    next.id = "result-art";
    next.alt = animal.alt || animal.name;
    if (animal.imageWidth) next.width = animal.imageWidth;
    if (animal.imageHeight) next.height = animal.imageHeight;
    next.addEventListener("load", function () {
      if (img !== next) return;
      frame.innerHTML = "";
      frame.appendChild(next);
      if (!opts.keepStatus && !opts.invalid) clearStatus();
    });
    next.addEventListener("error", function () {
      if (img !== next) return;
      showImageFail(animal, src);
    });
    next.src = src;

    if (opts.animate) {
      plate.classList.remove("is-updating");
      void plate.offsetWidth;
      plate.classList.add("is-updating");
    } else {
      plate.classList.remove("is-updating");
    }
  }

  function showImageFail(animal, src) {
    frame.innerHTML =
      '<div class="image-fail"><p>The picture didn\'t load. You can re-roll or try again.</p>' +
      '<button class="cta-tryagain" type="button">Try again</button></div>';
    showStatus("error", "The picture didn't load. You can re-roll or try again.");
    var tryBtn = frame.querySelector(".cta-tryagain");
    if (tryBtn) {
      tryBtn.addEventListener("click", function () {
        frame.innerHTML = '<div class="image-loading">Loading picture…</div>';
        showStatus("transient", "Loading picture…");
        var retry = document.createElement("img");
        img = retry;
        retry.className = "result-art";
        retry.alt = animal.alt || animal.name;
        if (animal.imageWidth) retry.width = animal.imageWidth;
        if (animal.imageHeight) retry.height = animal.imageHeight;
        retry.addEventListener("load", function () {
          if (img !== retry) return;
          frame.innerHTML = "";
          frame.appendChild(retry);
          clearStatus();
        });
        retry.addEventListener("error", function () {
          if (img !== retry) return;
          showImageFail(animal, src);
        });
        retry.src = src + (src.indexOf("?") >= 0 ? "&" : "?") + "retry=" + Date.now();
      });
    }
  }

  function generate(opts) {
    opts = opts || {};
    if (emptyMode) return;
    var next = pickRandom(currentFilter, current && current.slug);
    if (!next) {
      showEmpty();
      return;
    }
    showAnimal(next, { animate: true });
    // Re-roll and Generate replace the current history entry; they must not add one.
    replaceURL(true);
  }

  function saveCurrent() {
    if (!current) return;
    try {
      var raw = localStorage.getItem(SAVE_KEY);
      var list = raw ? JSON.parse(raw) : [];
      if (!Array.isArray(list)) list = [];
      var entry = { slug: current.slug, name: current.name, savedAt: new Date().toISOString() };
      list = list.filter(function (item) { return item && item.slug !== current.slug; });
      list.unshift(entry);
      localStorage.setItem(SAVE_KEY, JSON.stringify(list));
      var follow = document.createElement("p");
      follow.className = "status is-success";
      follow.setAttribute("aria-live", "polite");
      follow.textContent = "This list stays in this browser. It is not synced to an account.";
      showStatus("success", "Saved on this device.", [follow]);
    } catch (err) {
      showStatus("error", "Couldn't save on this device. Check whether your browser is blocking site data.");
    }
  }

  function shareField(url) {
    var input = document.createElement("input");
    input.className = "share-url";
    input.type = "text";
    input.readOnly = true;
    input.value = url;
    input.setAttribute("aria-label", "Share link");
    return input;
  }

  function shareCurrent() {
    if (!current) return;
    var url = shareUrlFor(current, currentFilter);
    function success() {
      showStatus("success", "Link copied.", [shareField(url)]);
    }
    function failure() {
      showStatus("error", "Couldn't copy the link. Copy it from the address bar, or try again.", [shareField(url)]);
    }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(url).then(success).catch(function () {
        fallbackCopy(url, success, failure);
      });
    } else {
      fallbackCopy(url, success, failure);
    }
  }

  function fallbackCopy(text, success, failure) {
    try {
      var ta = document.createElement("textarea");
      ta.value = text;
      ta.setAttribute("readonly", "");
      ta.style.position = "fixed";
      ta.style.left = "-9999px";
      document.body.appendChild(ta);
      ta.select();
      var ok = document.execCommand("copy");
      document.body.removeChild(ta);
      if (ok) success();
      else failure();
    } catch (err) {
      failure();
    }
  }

  function applyFromLocation(opts) {
    opts = opts || {};
    var params = new URLSearchParams(location.search);
    var lockedFilter = pageDefaultFilter();
    var filter = lockedFilter || normalizeFilter(params.get("filter"));
    var viewParam = params.get("view");
    var view = lockedFilter ? "card" : (viewParam ? normalizeView(viewParam) : pageDefaultView());
    var slug = params.get("animal");
    currentFilter = filter;
    currentView = view;
    setFilterUI(filter);
    setViewUI(view);

    if (slug) {
      var found = library.find(function (a) { return a.slug === slug; });
      var inPool = found && (!lockedFilter || found.category === lockedFilter);
      if (inPool) {
        showAnimal(found, { animate: !opts.initial });
        replaceURL(true);
      } else {
        var fallback = inFilter(getDefault(), filter) ? getDefault() : pickRandom(filter);
        showAnimal(fallback, { animate: false, invalid: true });
        replaceURL(true);
      }
      return;
    }

    if (opts.initial && filter === "all") {
      var def = getDefault();
      if (def) {
        showAnimal(def, { animate: false, reuseImage: true });
        replaceURL(false);
        return;
      }
    }

    var chosen = (filter !== "all" && inFilter(getDefault(), filter) && opts.initial)
      ? getDefault()
      : pickRandom(filter);
    if (!chosen) showEmpty();
    else showAnimal(chosen, { animate: !opts.initial });
    replaceURL(!!chosen && !opts.initial);
  }

  function isModifiedClick(event) {
    return event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey;
  }

  function toolIsActive() {
    var active = document.activeElement;
    if (!active || active === document.body || active === document.documentElement) return true;
    if (tool && tool.contains(active)) return true;
    return false;
  }

  function shortcutTargetIsExcluded(target) {
    var el = target;
    if (!el || el === document.body || el === document.documentElement) return false;
    if (el.isContentEditable) return true;
    var tag = (el.tagName || "").toLowerCase();
    if (tag === "input" || tag === "textarea" || tag === "select" || tag === "button") return true;
    if (el.closest && el.closest("button, input, textarea, select, [contenteditable='true']")) return true;
    return false;
  }

  function bind() {
    if (generateBtn) generateBtn.addEventListener("click", function () { generate(); });
    if (rerollBtn) rerollBtn.addEventListener("click", function () { generate(); });
    if (saveBtn) saveBtn.addEventListener("click", saveCurrent);
    if (shareBtn) shareBtn.addEventListener("click", shareCurrent);

    document.querySelectorAll(".chip[data-filter]").forEach(function (chip) {
      chip.addEventListener("click", function (event) {
        if (isModifiedClick(event)) return;
        event.preventDefault();
        var filter = normalizeFilter(chip.getAttribute("data-filter"));
        if (filter === currentFilter && !emptyMode) {
          setFilterUI(filter);
          return;
        }
        currentFilter = filter;
        setFilterUI(filter);
        var next = inFilter(current, filter) && current ? current : (inFilter(getDefault(), filter) ? getDefault() : pickRandom(filter));
        if (!next) {
          showEmpty();
          pushURL(false);
          return;
        }
        if (next !== current) showAnimal(next, { animate: true });
        else showAnimal(next, { animate: false });
        pushURL(true);
      });
    });

    function onViewClick(view) {
      return function (event) {
        if (isModifiedClick(event)) return;
        var href = event.currentTarget.getAttribute("href") || "";
        var path = href.split("?")[0];
        if (path && path !== location.pathname) return;
        event.preventDefault();
        if (currentView === view) return;
        currentView = view;
        setViewUI(view);
        if (plate) {
          plate.classList.remove("is-updating");
          void plate.offsetWidth;
          plate.classList.add("is-updating");
        }
        pushURL(!!current);
      };
    }
    var card = document.getElementById("view-card");
    var wheel = document.getElementById("view-wheel");
    if (card) card.addEventListener("click", onViewClick("card"));
    if (wheel) wheel.addEventListener("click", onViewClick("wheel"));

    var back = document.getElementById("cta-back");
    if (back) {
      back.addEventListener("click", function (event) {
        if (isModifiedClick(event)) return;
        event.preventDefault();
        if (tool) tool.focus({ preventScroll: false });
        generate();
        if (tool) tool.scrollIntoView({ block: "start" });
      });
    }

    document.addEventListener("keydown", function (event) {
      if (!toolIsActive()) return;
      if (event.metaKey || event.ctrlKey || event.altKey) return;
      if (shortcutTargetIsExcluded(event.target)) return;
      var key = event.key;
      if (key === " " || key === "Spacebar") {
        event.preventDefault();
        generate();
      } else if (key === "s" || key === "S") {
        event.preventDefault();
        shareCurrent();
      }
    });

    window.addEventListener("popstate", function () {
      applyFromLocation({ initial: false });
    });
  }

  function init() {
    bind();
    fetch(LIBRARY_URL, { credentials: "same-origin" })
      .then(function (res) {
        if (!res.ok) throw new Error("library " + res.status);
        return res.json();
      })
      .then(function (data) {
        library = (data && data.animals) ? data.animals : [];
        applyFromLocation({ initial: true });
      })
      .catch(function () {
        library = [{
          slug: "red-fox",
          name: "Red fox",
          category: "mammals",
          isDefault: true,
          image: "assets/animals/red-fox-alaska-smith.webp",
          imageWidth: 1200,
          imageHeight: 868,
          alt: "Red fox",
          fact_text: "Among living carnivores, this fox occurs naturally across more of the Northern Hemisphere than any other species.",
          fact_source_url: "https://en.wikipedia.org/wiki/Red_fox",
          fact_checked_date: "2026-11-29",
          credit: {
            author: "Gregory \"Slobirdr\" Smith",
            license: "CC BY-SA 2.0",
            licenseUrl: "https://creativecommons.org/licenses/by-sa/2.0",
            filePage: "https://commons.wikimedia.org/wiki/File:Alaska_Red_Fox_(Vulpes_vulpes).jpg",
            adaptation: "Scaled from the original photograph."
          }
        }];
        applyFromLocation({ initial: true });
      });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
