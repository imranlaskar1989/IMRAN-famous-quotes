(() => {
  "use strict";

  const THEME_STORAGE_KEY = "famous-quotes-theme";

  const state = {
    query: "",
    category: "",
    featuredQuote: null,
    matchingQuotes: [],
    totalMatching: 0,
    metadata: null,
    copyTimer: null,
    debounceTimer: null,
    quotesController: null,
    randomController: null,
  };

  const els = {
    totalBadge: document.getElementById("total-badge"),
    themeToggle: document.getElementById("theme-toggle"),
    poolIndicator: document.getElementById("pool-indicator"),
    heroContent: document.getElementById("hero-content"),
    heroEmpty: document.getElementById("hero-empty"),
    featuredText: document.getElementById("featured-text"),
    featuredAuthor: document.getElementById("featured-author"),
    featuredCategories: document.getElementById("featured-categories"),
    randomBtn: document.getElementById("random-btn"),
    copyBtn: document.getElementById("copy-btn"),
    heroResetBtn: document.getElementById("hero-reset-btn"),
    searchInput: document.getElementById("search-input"),
    authorList: document.getElementById("author-list"),
    clearFiltersBtn: document.getElementById("clear-filters-btn"),
    categoryChips: document.getElementById("category-chips"),
    resultsSummary: document.getElementById("results-summary"),
    exportCsvBtn: document.getElementById("export-csv-btn"),
    resultsGrid: document.getElementById("results-grid"),
    emptyState: document.getElementById("empty-state"),
    emptyResetBtn: document.getElementById("empty-reset-btn"),
  };

  function getInitialTheme() {
    const preset = document.documentElement.dataset.theme;
    if (preset === "dark" || preset === "light") {
      return preset;
    }
    try {
      const saved = localStorage.getItem(THEME_STORAGE_KEY);
      if (saved === "dark" || saved === "light") {
        return saved;
      }
    } catch (_) {}
    return window.matchMedia &&
      window.matchMedia("(prefers-color-scheme: dark)").matches
      ? "dark"
      : "light";
  }

  function applyTheme(theme, { persist = true } = {}) {
    const normalized = theme === "dark" ? "dark" : "light";
    document.documentElement.dataset.theme = normalized;
    if (els.themeToggle) {
      els.themeToggle.checked = normalized === "dark";
    }
    if (persist) {
      try {
        localStorage.setItem(THEME_STORAGE_KEY, normalized);
      } catch (_) {}
    }
  }

  function buildFilterParams(extra = {}) {
    const params = new URLSearchParams();
    if (state.query.trim()) {
      params.set("q", state.query.trim());
    }
    if (state.category.trim()) {
      params.set("category", state.category.trim());
    }
    Object.entries(extra).forEach(([key, value]) => {
      if (value !== null && value !== undefined && value !== "") {
        params.set(key, String(value));
      }
    });
    return params;
  }

  async function fetchJson(url, signal) {
    const response = await fetch(url, {
      headers: { Accept: "application/json" },
      signal,
    });
    const data = await response.json();
    return { ok: response.ok, status: response.status, data };
  }

  function hasActiveFilters() {
    return Boolean(state.query.trim() || state.category.trim());
  }

  function updateFilterControlsUI() {
    els.clearFiltersBtn.hidden = !hasActiveFilters();
    const chipButtons = els.categoryChips.querySelectorAll(".chip");
    chipButtons.forEach((btn) => {
      const chipCat = btn.dataset.category || "";
      const isActive = chipCat.toLowerCase() === state.category.toLowerCase();
      btn.classList.toggle("is-active", isActive);
      btn.setAttribute("aria-pressed", String(isActive));
    });
  }

  function createTagButton(categoryName) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "tag";
    button.textContent = categoryName;
    button.title = `Filter by ${categoryName}`;
    button.addEventListener("click", (event) => {
      event.stopPropagation();
      selectCategory(categoryName);
    });
    return button;
  }

  function renderFeaturedQuote() {
    if (!state.featuredQuote) {
      els.heroContent.hidden = true;
      els.heroEmpty.hidden = false;
      els.poolIndicator.textContent = "0 matching quotes";
      return;
    }

    els.heroContent.hidden = false;
    els.heroEmpty.hidden = true;

    const { text, author, categories } = state.featuredQuote;
    els.featuredText.textContent = `\u201C${text}\u201D`;
    els.featuredAuthor.textContent = author;

    els.featuredCategories.replaceChildren();
    categories.forEach((category) => {
      els.featuredCategories.appendChild(createTagButton(category));
    });

    if (hasActiveFilters()) {
      const noun = state.totalMatching === 1 ? "quote" : "quotes";
      els.poolIndicator.textContent = `Drawing from ${state.totalMatching} matching ${noun}`;
    } else if (state.metadata) {
      els.poolIndicator.textContent = `Drawing from all ${state.metadata.total_quotes} quotes`;
    } else {
      els.poolIndicator.textContent = "";
    }

    els.randomBtn.disabled = state.totalMatching <= 1;
    els.randomBtn.title =
      state.totalMatching <= 1
        ? "Only one quote matches the current filter"
        : "Show another random quote";
  }

  function renderSummary() {
    const count = state.matchingQuotes.length;
    const noun = count === 1 ? "quote" : "quotes";
    const parts = [`Showing ${count} ${noun}`];

    if (state.query.trim()) {
      parts.push(`matching "${state.query.trim()}"`);
    }
    if (state.category.trim()) {
      parts.push(`in ${state.category.trim()}`);
    }

    els.resultsSummary.textContent = parts.join(" ");
    els.exportCsvBtn.disabled = count === 0;
    els.exportCsvBtn.title =
      count === 0
        ? "No matching quotes to export"
        : `Export ${count} matching ${noun} to CSV`;
  }

  function renderResultsGrid() {
    renderSummary();
    els.resultsGrid.replaceChildren();

    if (state.matchingQuotes.length === 0) {
      els.emptyState.hidden = false;
      return;
    }

    els.emptyState.hidden = true;
    const fragment = document.createDocumentFragment();
    const featuredId = state.featuredQuote ? state.featuredQuote.id : null;

    state.matchingQuotes.forEach((quote) => {
      const card = document.createElement("article");
      card.className = "quote-card";
      card.tabIndex = 0;
      card.setAttribute("role", "button");
      card.setAttribute("aria-label", `Feature quote by ${quote.author}`);
      card.dataset.quoteId = String(quote.id);

      if (quote.id === featuredId) {
        card.classList.add("is-featured");
      }

      const textEl = document.createElement("p");
      textEl.className = "quote-card-text";
      textEl.textContent = `\u201C${quote.text}\u201D`;

      const footerEl = document.createElement("div");
      footerEl.className = "quote-card-footer";

      const authorRowEl = document.createElement("div");
      authorRowEl.className = "quote-card-author-row";

      const authorBtn = document.createElement("button");
      authorBtn.type = "button";
      authorBtn.className = "quote-card-author";
      authorBtn.textContent = `\u2014 ${quote.author}`;
      authorBtn.title = `Filter quotes by ${quote.author}`;
      authorBtn.addEventListener("click", (event) => {
        event.stopPropagation();
        selectAuthor(quote.author);
      });

      const copyCardBtn = document.createElement("button");
      copyCardBtn.type = "button";
      copyCardBtn.className = "btn-card-copy";
      copyCardBtn.textContent = "Copy to Clipboard";
      copyCardBtn.title = "Copy quote to clipboard";
      copyCardBtn.setAttribute(
        "aria-label",
        `Copy quote by ${quote.author} to clipboard`
      );

      let cardCopyTimer = null;
      copyCardBtn.addEventListener("click", async (event) => {
        event.stopPropagation();
        const copied = await copyQuoteToClipboard(quote);
        if (!copied) {
          return;
        }
        copyCardBtn.textContent = "Copied!";
        copyCardBtn.classList.add("is-copied");
        if (cardCopyTimer) {
          clearTimeout(cardCopyTimer);
        }
        cardCopyTimer = setTimeout(() => {
          copyCardBtn.textContent = "Copy to Clipboard";
          copyCardBtn.classList.remove("is-copied");
        }, 1800);
      });

      authorRowEl.append(authorBtn, copyCardBtn);

      const tagsEl = document.createElement("div");
      tagsEl.className = "tag-list";
      quote.categories.forEach((cat) => {
        tagsEl.appendChild(createTagButton(cat));
      });

      footerEl.append(authorRowEl, tagsEl);
      card.append(textEl, footerEl);

      const promoteQuote = () => {
        state.featuredQuote = quote;
        renderFeaturedQuote();
        highlightFeaturedCard();
        document.querySelector(".hero-section").scrollIntoView({
          behavior: "smooth",
          block: "nearest",
        });
      };

      card.addEventListener("click", promoteQuote);
      card.addEventListener("keydown", (event) => {
        if (event.key === "Enter" || event.key === " ") {
          event.preventDefault();
          promoteQuote();
        }
      });

      fragment.appendChild(card);
    });

    els.resultsGrid.appendChild(fragment);
  }

  function highlightFeaturedCard() {
    const featuredId = state.featuredQuote ? String(state.featuredQuote.id) : null;
    els.resultsGrid.querySelectorAll(".quote-card").forEach((card) => {
      card.classList.toggle("is-featured", card.dataset.quoteId === featuredId);
    });
  }

  function renderMetadata(metadata) {
    state.metadata = metadata;
    els.totalBadge.textContent = `${metadata.total_quotes} Quotes`;

    els.authorList.replaceChildren();
    metadata.authors.forEach((item) => {
      const option = document.createElement("option");
      option.value = item.name;
      els.authorList.appendChild(option);
    });

    els.categoryChips.replaceChildren();
    const allChip = createCategoryChip("All", "", metadata.total_quotes);
    els.categoryChips.appendChild(allChip);

    metadata.categories.forEach((item) => {
      els.categoryChips.appendChild(
        createCategoryChip(item.name, item.name, item.count)
      );
    });

    updateFilterControlsUI();
  }

  function createCategoryChip(label, value, count) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "chip";
    btn.dataset.category = value;
    btn.setAttribute("aria-pressed", "false");

    const nameSpan = document.createElement("span");
    nameSpan.textContent = label;

    const countSpan = document.createElement("span");
    countSpan.className = "chip-count";
    countSpan.textContent = `(${count})`;

    btn.append(nameSpan, countSpan);
    btn.addEventListener("click", () => {
      selectCategory(value);
    });
    return btn;
  }

  async function fetchRandomQuote({ excludeCurrent = true } = {}) {
    if (state.randomController) {
      state.randomController.abort();
    }
    state.randomController = new AbortController();

    const extra = {};
    if (excludeCurrent && state.featuredQuote) {
      extra.exclude_id = state.featuredQuote.id;
    }

    const params = buildFilterParams(extra);
    const queryString = params.toString();
    const url = queryString
      ? `/api/quotes/random?${queryString}`
      : "/api/quotes/random";

    try {
      const { ok, data } = await fetchJson(url, state.randomController.signal);
      if (ok && data.quote) {
        state.featuredQuote = data.quote;
        state.totalMatching = data.total_matching;
      } else {
        state.featuredQuote = null;
        state.totalMatching = 0;
      }
      renderFeaturedQuote();
      highlightFeaturedCard();
    } catch (error) {
      if (error.name !== "AbortError") {
        console.error("Failed to fetch random quote:", error);
      }
    }
  }

  async function refreshFilteredQuotes({ refreshFeaturedIfNeeded = true } = {}) {
    if (state.quotesController) {
      state.quotesController.abort();
    }
    state.quotesController = new AbortController();

    const params = buildFilterParams();
    const queryString = params.toString();
    const url = queryString ? `/api/quotes?${queryString}` : "/api/quotes";

    try {
      const { ok, data } = await fetchJson(url, state.quotesController.signal);
      if (!ok) {
        return;
      }

      state.matchingQuotes = data.quotes;
      state.totalMatching = data.total;

      const currentStillMatches =
        state.featuredQuote &&
        state.matchingQuotes.some((q) => q.id === state.featuredQuote.id);

      if (state.totalMatching === 0) {
        state.featuredQuote = null;
        renderFeaturedQuote();
        renderResultsGrid();
        return;
      }

      if (refreshFeaturedIfNeeded && !currentStillMatches) {
        await fetchRandomQuote({ excludeCurrent: false });
      } else {
        renderFeaturedQuote();
      }
      renderResultsGrid();
    } catch (error) {
      if (error.name !== "AbortError") {
        console.error("Failed to fetch quotes:", error);
      }
    }
  }

  function selectAuthor(authorName) {
    state.query = authorName;
    els.searchInput.value = authorName;
    updateFilterControlsUI();
    refreshFilteredQuotes({ refreshFeaturedIfNeeded: true });
  }

  function selectCategory(categoryName) {
    if (
      categoryName &&
      state.category.toLowerCase() === categoryName.toLowerCase()
    ) {
      state.category = "";
    } else {
      state.category = categoryName;
    }
    updateFilterControlsUI();
    refreshFilteredQuotes({ refreshFeaturedIfNeeded: true });
  }

  function resetFilters() {
    state.query = "";
    state.category = "";
    els.searchInput.value = "";
    updateFilterControlsUI();
    refreshFilteredQuotes({ refreshFeaturedIfNeeded: true });
  }

  async function writeTextToClipboard(text) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      await navigator.clipboard.writeText(text);
      return;
    }
    const helper = document.createElement("textarea");
    helper.value = text;
    helper.setAttribute("readonly", "");
    helper.style.position = "absolute";
    helper.style.left = "-9999px";
    document.body.appendChild(helper);
    helper.select();
    document.execCommand("copy");
    document.body.removeChild(helper);
  }

  async function copyQuoteToClipboard(quote) {
    if (!quote) {
      return false;
    }
    const formatted = `"${quote.text}" — ${quote.author}`;
    try {
      await writeTextToClipboard(formatted);
      return true;
    } catch (error) {
      console.error("Copy failed:", error);
      return false;
    }
  }

  async function copyFeaturedQuote() {
    const copied = await copyQuoteToClipboard(state.featuredQuote);
    if (!copied) {
      return;
    }
    els.copyBtn.textContent = "Copied!";
    if (state.copyTimer) {
      clearTimeout(state.copyTimer);
    }
    state.copyTimer = setTimeout(() => {
      els.copyBtn.textContent = "Copy Quote";
    }, 1800);
  }

  function exportMatchingQuotesToCsv() {
    if (state.matchingQuotes.length === 0) {
      return;
    }
    const params = buildFilterParams();
    const queryString = params.toString();
    const url = queryString
      ? `/api/quotes/export?${queryString}`
      : "/api/quotes/export";

    const link = document.createElement("a");
    link.href = url;
    link.download = "famous-quotes.csv";
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  }

  function bindEvents() {
    if (els.themeToggle) {
      els.themeToggle.addEventListener("change", () => {
        applyTheme(els.themeToggle.checked ? "dark" : "light");
      });
    }

    els.randomBtn.addEventListener("click", () => {
      fetchRandomQuote({ excludeCurrent: true });
    });

    els.copyBtn.addEventListener("click", copyFeaturedQuote);
    els.exportCsvBtn.addEventListener("click", exportMatchingQuotesToCsv);

    els.featuredAuthor.addEventListener("click", () => {
      if (state.featuredQuote) {
        selectAuthor(state.featuredQuote.author);
      }
    });

    els.searchInput.addEventListener("input", () => {
      state.query = els.searchInput.value;
      updateFilterControlsUI();

      if (state.debounceTimer) {
        clearTimeout(state.debounceTimer);
      }
      state.debounceTimer = setTimeout(() => {
        refreshFilteredQuotes({ refreshFeaturedIfNeeded: true });
      }, 180);
    });

    els.clearFiltersBtn.addEventListener("click", resetFilters);
    els.heroResetBtn.addEventListener("click", resetFilters);
    els.emptyResetBtn.addEventListener("click", resetFilters);

    document.addEventListener("keydown", (event) => {
      if (event.metaKey || event.ctrlKey || event.altKey) {
        return;
      }
      const tag = document.activeElement
        ? document.activeElement.tagName.toLowerCase()
        : "";
      if (tag === "input" || tag === "textarea" || tag === "select") {
        return;
      }
      if (event.key === "r" || event.key === "R") {
        if (!els.randomBtn.disabled) {
          event.preventDefault();
          fetchRandomQuote({ excludeCurrent: true });
        }
      }
    });
  }

  async function init() {
    applyTheme(getInitialTheme(), { persist: false });
    bindEvents();
    try {
      const [metaRes, randomRes, quotesRes] = await Promise.all([
        fetchJson("/api/metadata"),
        fetchJson("/api/quotes/random"),
        fetchJson("/api/quotes"),
      ]);

      if (metaRes.ok) {
        renderMetadata(metaRes.data);
      }
      if (randomRes.ok && randomRes.data.quote) {
        state.featuredQuote = randomRes.data.quote;
        state.totalMatching = randomRes.data.total_matching;
      }
      if (quotesRes.ok) {
        state.matchingQuotes = quotesRes.data.quotes;
        state.totalMatching = quotesRes.data.total;
      }

      renderFeaturedQuote();
      renderResultsGrid();
    } catch (error) {
      console.error("Failed to initialize application:", error);
      els.featuredText.textContent =
        "Unable to load quotes. Please ensure the Flask server is running.";
    }
  }

  document.addEventListener("DOMContentLoaded", init);
})();
