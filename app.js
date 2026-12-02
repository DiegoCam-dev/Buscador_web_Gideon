/* Controla la búsqueda, los resultados y las interacciones de la interfaz web. */
let currentQuery = "";
let currentAlpha = 0.8;
let debounceTimer = null;
const storedTheme = localStorage.getItem("gideon_theme") || localStorage.getItem("searchri_theme");
let currentTheme = storedTheme === "light" ? "light" : "dark";

document.documentElement.setAttribute("data-theme", currentTheme);

const homeView = document.getElementById("home-view");
const resultsView = document.getElementById("results-view");
const homeInput = document.getElementById("home-search-input");
const topInput = document.getElementById("top-search-input");
const homeClearBtn = document.getElementById("home-clear-btn");
const topClearBtn = document.getElementById("top-clear-btn");
const alphaSlider = document.getElementById("alpha-slider");
const topAlphaSlider = document.getElementById("top-alpha-slider");
const resultsList = document.getElementById("results-list");
const resultsMeta = document.getElementById("results-meta");
const liveLatency = document.getElementById("live-latency");

const nlpPanel = document.getElementById("nlp-inspector-panel");
const nlpTokensList = document.getElementById("nlp-tokens-list");

const docModal = document.getElementById("doc-modal");
const modalDocId = document.getElementById("modal-doc-id");
const modalTitle = document.getElementById("modal-title");
const modalWordCount = document.getElementById("modal-word-count");
const modalOutlinksCount = document.getElementById("modal-outlinks-count");
const modalPagerankVal = document.getElementById("modal-pagerank-val");
const modalOutlinksList = document.getElementById("modal-outlinks-list");
const modalContent = document.getElementById("modal-content");

if (homeInput) {
  homeInput.addEventListener("input", (e) => {
    homeClearBtn.style.display = e.target.value ? "block" : "none";
  });
}

if (topInput) {
  topInput.addEventListener("input", (e) => {
    topClearBtn.style.display = e.target.value ? "block" : "none";
  });
}

function clearSearch(source) {
  if (source === "home") {
    homeInput.value = "";
    homeClearBtn.style.display = "none";
    homeInput.focus();
  } else {
    topInput.value = "";
    topClearBtn.style.display = "none";
    topInput.focus();
  }
}

function toggleTheme() {
  currentTheme = (currentTheme === "dark") ? "light" : "dark";
  document.documentElement.setAttribute("data-theme", currentTheme);
  localStorage.setItem("gideon_theme", currentTheme);
}

function toggleRankingControls() {
  const controls = document.getElementById("ranking-controls");
  const button = document.getElementById("ranking-toggle");
  if (!controls || !button) return;

  controls.hidden = !controls.hidden;
  const isExpanded = !controls.hidden;
  button.setAttribute("aria-expanded", String(isExpanded));
  const label = button.querySelector("span");
  if (label) {
    label.textContent = isExpanded
      ? "Ocultar opciones de búsqueda"
      : "Mostrar opciones de búsqueda";
  }
}

function toggleSerpRankingControls() {
  const controls = document.getElementById("serp-alpha-control");
  const button = document.getElementById("serp-ranking-toggle");
  if (!controls || !button) return;

  controls.hidden = !controls.hidden;
  const isExpanded = !controls.hidden;
  button.setAttribute("aria-expanded", String(isExpanded));
  button.setAttribute("aria-label", isExpanded
    ? "Ocultar ponderación de resultados"
    : "Mostrar ponderación de resultados");
}

function updateAlphaLabel(val) {
  currentAlpha = parseFloat(val);
  const bm25Pct = Math.round(currentAlpha * 100);
  const prPct = Math.round((1 - currentAlpha) * 100);

  const alphaLabel = document.getElementById("alpha-val-label");
  const bm25Label = document.getElementById("bm25-pct");
  const prLabel = document.getElementById("pr-pct");

  if (alphaLabel) alphaLabel.textContent = `α = ${currentAlpha.toFixed(2)}`;
  if (bm25Label) bm25Label.textContent = `${bm25Pct}%`;
  if (prLabel) prLabel.textContent = `${prPct}%`;

  if (topAlphaSlider) {
    topAlphaSlider.value = currentAlpha;
    const topAlphaVal = document.getElementById("top-alpha-val");
    const topBm25 = document.getElementById("top-bm25-pct");
    const topPr = document.getElementById("top-pr-pct");
    if (topAlphaVal) topAlphaVal.textContent = currentAlpha.toFixed(2);
    if (topBm25) topBm25.textContent = `${bm25Pct}%`;
    if (topPr) topPr.textContent = `${prPct}%`;
  }
}

function syncAlphaAndSearch(val) {
  currentAlpha = parseFloat(val);
  if (alphaSlider) alphaSlider.value = currentAlpha;
  updateAlphaLabel(val);

  const navigationState = window.history.state;
  if (navigationState && navigationState.view === "results") {
    window.history.replaceState(
      { view: "results", query: currentQuery, alpha: currentAlpha },
      "",
      window.location.href
    );
  }

  clearTimeout(debounceTimer);
  debounceTimer = setTimeout(() => {
    if (currentQuery) {
      executeSearch(currentQuery, currentAlpha);
    }
  }, 130);
}

function triggerSearch() {
  const isHome = (resultsView.style.display === "none");
  const query = isHome ? homeInput.value.trim() : topInput.value.trim();
  if (!query) return;

  showSearchResults(query, currentAlpha, true);
}

function showSearchResults(query, alpha, addHistoryEntry) {
  currentQuery = query;
  currentAlpha = alpha;
  if (homeInput) homeInput.value = query;
  if (topInput) topInput.value = query;
  if (alphaSlider) alphaSlider.value = currentAlpha;
  updateAlphaLabel(currentAlpha);

  if (addHistoryEntry) {
    window.history.pushState(
      { view: "results", query: currentQuery, alpha: currentAlpha },
      "",
      window.location.href
    );
  }

  homeView.style.display = "none";
  resultsView.style.display = "block";
  document.body.classList.remove("home-mode");

  executeSearch(currentQuery, currentAlpha);
}

function goHome() {
  const navigationState = window.history.state;
  if (!navigationState || navigationState.view !== "home") {
    window.history.pushState({ view: "home" }, "", window.location.href);
  }

  showHomeView();
}

function showHomeView() {
  resultsView.style.display = "none";
  homeView.style.display = "flex";
  document.body.classList.add("home-mode");
  if (homeInput) homeInput.value = "";
  if (topInput) topInput.value = "";
  if (homeClearBtn) homeClearBtn.style.display = "none";
  if (topClearBtn) topClearBtn.style.display = "none";
  if (nlpPanel) nlpPanel.style.display = "none";
  if (docModal) docModal.style.display = "none";
  window.scrollTo({ top: 0, behavior: "smooth" });
  if (homeInput) homeInput.focus();
}

function quickQuery(text) {
  if (homeInput) homeInput.value = text;
  if (topInput) topInput.value = text;
  triggerSearch();
}

function toggleResultMetrics(button) {
  const metrics = button.closest(".serp-metrics-wrap").querySelector(".serp-metrics-bar");
  if (!metrics) return;

  metrics.hidden = !metrics.hidden;
  button.setAttribute("aria-expanded", String(!metrics.hidden));
  button.textContent = metrics.hidden ? "Ver métricas" : "Ocultar métricas";
}

function toggleNlpPanel() {
  if (!nlpPanel) return;
  const isHidden = (nlpPanel.style.display === "none");
  nlpPanel.style.display = isHidden ? "block" : "none";
}

function highlightQueryTerms(text, query) {
  if (!text || !query) return text;
  const terms = query
    .toLowerCase()
    .split(/\s+/)
    .filter(t => t.length > 2)
    .map(t => t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'));

  if (terms.length === 0) return text;

  const regex = new RegExp(`(${terms.join('|')})`, 'gi');
  return text.replace(regex, '<mark class="kw-mark">$1</mark>');
}

async function executeSearch(query, alpha) {
  resultsMeta.innerHTML = `Buscando <em>"${escapeHtml(query)}"</em> con &alpha; = ${alpha.toFixed(2)}...`;
  resultsList.innerHTML = `
    <div style="padding: 3rem 1rem; text-align: center; color: var(--text-muted);">
      <p style="font-size: 0.95rem;">Consultando índice invertido BM25 y grafo PageRank en memoria...</p>
    </div>
  `;

  try {
    const url = `/api/search?q=${encodeURIComponent(query)}&top_k=15&alpha=${alpha}`;
    const startTime = performance.now();
    const response = await fetch(url);

    if (!response.ok) {
      throw new Error(`Error HTTP (${response.status})`);
    }

    const data = await response.json();
    const clientElapsed = (performance.now() - startTime).toFixed(1);

    if (liveLatency) {
      liveLatency.textContent = `⚡ ${data.execution_time_ms} ms`;
    }

    renderResults(data, clientElapsed);
  } catch (err) {
    resultsMeta.innerHTML = `<span class="search-error-text">Error en la búsqueda: ${escapeHtml(err.message)}</span>`;
    resultsList.innerHTML = `
      <div class="serp-card search-error-card">
        <h3 class="search-error-text">Fallo de comunicación con la API</h3>
        <p style="color: var(--text-muted); font-size: 0.9rem; margin-top: 0.5rem;">
          Verifica que el servidor FastAPI esté escuchando activamente en <code>http://127.0.0.1:8000</code>.
        </p>
      </div>
    `;
  }
}

function renderResults(data, clientElapsed) {
  const { results, total_results, execution_time_ms, query, parameters, query_tokens } = data;

  const bm25Pct = Math.round(parameters.alpha * 100);
  const prPct = Math.round((1 - parameters.alpha) * 100);

  resultsMeta.innerHTML = `
    <strong>${total_results}</strong> resultados 
    (${execution_time_ms} ms servidor &bull; ${clientElapsed} ms total) &bull; 
    Ponderación: <strong>BM25: ${bm25Pct}%</strong> | <strong>PageRank: ${prPct}%</strong>
  `;

  if (nlpTokensList && query_tokens) {
    if (query_tokens.length > 0) {
      nlpTokensList.innerHTML = query_tokens
        .map(t => `<span class="stem-chip">${escapeHtml(t)}</span>`)
        .join("");
    } else {
      nlpTokensList.innerHTML = "<em style='font-size:0.8rem;color:var(--text-muted);'>Sin tokens válidos</em>";
    }
  }

  if (!results || results.length === 0) {
    resultsList.innerHTML = `
      <div class="serp-card" style="text-align: center; padding: 3rem 1.5rem;">
        <h3 style="font-size: 1.2rem; color: var(--text-main); margin-bottom: 0.6rem;">
          No se encontraron documentos para "<strong>${escapeHtml(query)}</strong>"
        </h3>
        <p style="color: var(--text-muted); font-size: 0.92rem; max-width: 520px; margin: 0 auto;">
          Intenta con términos más amplios, sinónimos o amplía el factor &alpha; para dar más peso al vocabulario léxico.
        </p>
      </div>
    `;
    return;
  }

  let html = "";
  results.forEach((item) => {
    const highlightedTitle = highlightQueryTerms(escapeHtml(item.title), query);
    const highlightedSnippet = highlightQueryTerms(escapeHtml(item.snippet), query);
    const docPath = `academic/corpus/${item.doc_id.toLowerCase()}`;

    html += `
      <article class="serp-card">
        <div class="serp-card-top">
          <div class="serp-path-meta">
            <span class="path-icon">RI</span>
            <span class="path-url">${docPath}</span>
          </div>
          <span class="doc-tag-code">${item.doc_id.toUpperCase()}</span>
        </div>

        <h2 class="serp-title-link" onclick="openDocModal('${item.doc_id}')">
          ${highlightedTitle}
        </h2>

        <p class="serp-snippet-body">
          ${highlightedSnippet}
        </p>

        <div class="serp-metrics-wrap">
          <button type="button" class="btn-metrics-toggle" aria-expanded="false" onclick="toggleResultMetrics(this)">
            Ver métricas
          </button>
          <div class="serp-metrics-bar" hidden>
          <div class="metrics-chips-group">
            <span class="serp-badge score" title="Puntaje Híbrido Ponderado">
              ★ Score: ${item.score_final.toFixed(4)}
            </span>
            <span class="serp-badge bm25" title="Relevancia Léxica BM25 (Norm: ${item.score_bm25_norm})">
              BM25: ${item.score_bm25.toFixed(2)}
            </span>
            <span class="serp-badge pr" title="Autoridad de Hipervínculos PageRank">
              PR: ${item.score_pagerank.toFixed(4)}
            </span>
            <span class="serp-badge" style="background: var(--bg-surface-elevated); color: var(--text-muted); border: 1px solid var(--border-subtle);" title="Ponderación aplicada">
              α: ${parameters.alpha.toFixed(2)}
            </span>
          </div>
            <button type="button" class="btn-card-read" onclick="openDocModal('${item.doc_id}')">
              Leer artículo &rarr;
            </button>
          </div>
        </div>
      </article>
    `;
  });

  resultsList.innerHTML = html;
}

async function openDocModal(docId) {
  docModal.style.display = "flex";
  modalDocId.textContent = docId.toUpperCase();
  modalTitle.textContent = "Cargando documento...";
  modalContent.innerHTML = "<em>Recuperando texto completo desde el corpus JSON...</em>";
  modalOutlinksList.innerHTML = "";

  try {
    const res = await fetch(`/api/doc/${docId}`);
    if (!res.ok) throw new Error("Documento no encontrado.");
    const doc = await res.json();

    modalTitle.textContent = doc.title;
    modalWordCount.textContent = `${doc.word_count.toLocaleString()} palabras`;
    modalOutlinksCount.textContent = `${doc.outlinks.length} outlinks`;
    if (modalPagerankVal) {
      modalPagerankVal.textContent = `PageRank: ${Number(doc.pagerank_score).toFixed(4)}`;
    }

    let outlinksHtml = "";
    doc.outlinks.forEach(outId => {
      outlinksHtml += `<button type="button" class="outlink-jump-pill" onclick="openDocModal('${outId}')">${outId}</button>`;
    });
    modalOutlinksList.innerHTML = outlinksHtml || "<em style='font-size:0.8rem;color:var(--text-muted);'>Sin enlaces salientes</em>";

    modalContent.textContent = doc.content;
  } catch (err) {
    modalTitle.textContent = `Error al abrir documento ${docId}`;
    modalContent.innerHTML = `<span class="modal-error">${escapeHtml(err.message)}</span>`;
  }
}

function closeDocModal() {
  docModal.style.display = "none";
}

function closeModal(e) {
  if (e.target === docModal) {
    closeDocModal();
  }
}

document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && docModal.style.display === "flex") {
    closeDocModal();
  }
});

function escapeHtml(str) {
  if (!str) return "";
  return str
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");
}

function restoreNavigationState(state) {
  if (state && state.view === "results" && typeof state.query === "string" && state.query.trim()) {
    const alpha = Number.isFinite(state.alpha) ? state.alpha : 0.8;
    showSearchResults(state.query, alpha, false);
    return;
  }

  showHomeView();
}

window.addEventListener("popstate", (event) => {
  restoreNavigationState(event.state);
});

const initialNavigationState = window.history.state;
if (initialNavigationState && initialNavigationState.view === "results") {
  restoreNavigationState(initialNavigationState);
} else {
  window.history.replaceState({ view: "home" }, "", window.location.href);
}
