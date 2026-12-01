const navigation = document.querySelector("#navigation");
const menuButton = document.querySelector(".menu-toggle");

function toggleMenu(open) {
  menuButton.setAttribute("aria-expanded", String(open));
  navigation.classList.toggle("open", open);
}

menuButton.addEventListener("click", () => toggleMenu(menuButton.getAttribute("aria-expanded") === "false"));
navigation.addEventListener("click", (event) => {
  if (event.target.closest("a")) toggleMenu(false);
});
document.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && menuButton.getAttribute("aria-expanded") === "true") {
    toggleMenu(false);
    menuButton.focus();
  }
});

const filters = document.querySelector(".filters");
if (filters) {
  filters.classList.add("enabled");
  filters.addEventListener("click", (event) => {
    const selected = event.target.closest("[data-filter]");
    if (!selected) return;
    for (const button of filters.querySelectorAll("button")) {
      button.setAttribute("aria-pressed", String(button === selected));
    }
    for (const card of document.querySelectorAll(".story-card")) {
      card.hidden = selected.dataset.filter !== "all" && card.dataset.category !== selected.dataset.filter;
    }
  });
}

const dialog = document.querySelector(".search-dialog");
const searchButton = document.querySelector(".search-toggle");
const query = document.querySelector("#search-query");
const results = dialog.querySelector(".search-results");
const status = dialog.querySelector(".search-status");
let articles = [];
let indexRequest;
let searchFailed = false;

function updateResults() {
  const terms = query.value.trim().toLocaleLowerCase().split(/\s+/).filter(Boolean);
  const matching = articles.filter((article) => {
    const haystack = [article.title, article.category, article.description, article.text].join(" ").toLocaleLowerCase();
    return terms.every((term) => haystack.includes(term));
  });

  results.replaceChildren();
  status.hidden = Boolean(matching.length) || (articles.length === 0 && !searchFailed);
  status.textContent = searchFailed
    ? (document.documentElement.lang === "en" ? "Search could not load. Reopen it to retry." : "搜索加载失败。请关闭后重试。")
    : dialog.dataset.empty;

  const home = new URL(document.body.dataset.home, document.baseURI);
  for (const article of matching) {
    const row = document.createElement("li");
    const link = document.createElement("a");
    const title = document.createElement("strong");
    const summary = document.createElement("span");
    link.href = new URL(article.path, home);
    title.textContent = article.title;
    summary.textContent = article.description;
    link.append(title, summary);
    row.append(link);
    results.append(row);
  }
}

function openSearch() {
  if (dialog.open) return;
  dialog.showModal();
  query.focus();
  if (!indexRequest) {
    searchFailed = false;
    indexRequest = fetch(document.body.dataset.index)
      .then((response) => {
        if (!response.ok) throw new Error("Search index is unavailable");
        return response.json();
      })
      .then((index) => { articles = index; })
      .catch(() => {
        searchFailed = true;
        indexRequest = undefined;
      })
      .finally(updateResults);
  }
  updateResults();
}

searchButton.addEventListener("click", openSearch);
query.addEventListener("input", updateResults);
dialog.addEventListener("keydown", (event) => {
  if (event.key === "Escape") {
    event.preventDefault();
    dialog.close();
  }
});
document.addEventListener("keydown", (event) => {
  if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k") {
    event.preventDefault();
    openSearch();
  }
});

dialog.addEventListener("click", (event) => {
  if (event.target === dialog) {
    const bounds = dialog.getBoundingClientRect();
    if (event.clientX < bounds.left || event.clientX > bounds.right ||
        event.clientY < bounds.top || event.clientY > bounds.bottom) {
      dialog.close();
    }
  }
});
