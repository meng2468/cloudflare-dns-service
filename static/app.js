const form = document.getElementById("search-form");
const input = document.getElementById("domain-input");
const btn = document.getElementById("search-btn");
const resultEl = document.getElementById("result");
const suggestionsEl = document.getElementById("suggestions");
const suggestionsList = document.getElementById("suggestions-list");

const ALTERNATIVE_TLDS = ["com", "net", "org", "io", "co", "dev", "app", "xyz"];

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  const raw = input.value.trim().toLowerCase();
  if (!raw) return;

  // If the user typed just a name without a TLD, default to .com
  const domain = raw.includes(".") ? raw : `${raw}.com`;

  await searchDomain(domain);
});

async function searchDomain(domain) {
  setLoading(true);
  resultEl.classList.add("hidden");
  suggestionsEl.classList.add("hidden");

  try {
    const resp = await fetch(`/api/domains/search?domain=${encodeURIComponent(domain)}`);
    if (!resp.ok) {
      const err = await resp.json().catch(() => ({}));
      throw new Error(err.detail || `Request failed (${resp.status})`);
    }
    const data = await resp.json();
    renderResult(data);
    loadSuggestions(domain);
  } catch (err) {
    resultEl.innerHTML = `<p class="error-text">${escapeHtml(err.message)}</p>`;
    resultEl.className = "result";
    resultEl.classList.remove("hidden");
  } finally {
    setLoading(false);
  }
}

function renderResult(data) {
  const isAvailable = data.available;
  const badgeClass = isAvailable ? "available" : "taken";
  const badgeText = isAvailable ? "Available" : "Taken";

  let pricingHtml = "";
  if (data.pricing) {
    const items = [];
    if (data.pricing.register != null) {
      items.push(priceItem("Register", data.pricing.register));
    }
    if (data.pricing.renew != null) {
      items.push(priceItem("Renew", data.pricing.renew));
    }
    if (data.pricing.transfer != null) {
      items.push(priceItem("Transfer", data.pricing.transfer));
    }
    if (items.length) {
      pricingHtml = `<div class="pricing-row">${items.join("")}</div>`;
    }
  }

  let detailHtml = "";
  if (!isAvailable && data.current_registrar) {
    detailHtml = `<div class="detail-row">Registrar: ${escapeHtml(data.current_registrar)}</div>`;
  }
  if (!data.supported_tld) {
    detailHtml = `<div class="detail-row">This TLD is not supported by Cloudflare Registrar</div>`;
  }

  resultEl.innerHTML = `
    <div class="result-header">
      <span class="result-domain">${escapeHtml(data.domain)}</span>
      <span class="badge ${badgeClass}">${badgeText}</span>
    </div>
    ${detailHtml}
    ${pricingHtml}
  `;
  resultEl.className = `result ${badgeClass}`;
}

function priceItem(label, value) {
  const formatted = typeof value === "number" ? `$${value.toFixed(2)}` : `$${value}`;
  return `
    <div class="price-item">
      <span class="price-label">${label}</span>
      <span class="price-value">${formatted}</span>
    </div>`;
}

async function loadSuggestions(domain) {
  const name = domain.split(".")[0];
  const currentTld = domain.split(".").slice(1).join(".");
  const otherTlds = ALTERNATIVE_TLDS.filter((t) => t !== currentTld);

  suggestionsList.innerHTML = "";
  suggestionsEl.classList.remove("hidden");

  const fetches = otherTlds.map(async (tld) => {
    const alt = `${name}.${tld}`;
    try {
      const resp = await fetch(`/api/domains/search?domain=${encodeURIComponent(alt)}`);
      if (!resp.ok) return null;
      return await resp.json();
    } catch {
      return null;
    }
  });

  const results = await Promise.all(fetches);

  const cards = results
    .filter((r) => r !== null)
    .map((r) => {
      const avail = r.available;
      const priceStr = r.pricing?.register != null ? `$${Number(r.pricing.register).toFixed(2)}/yr` : "";
      const statusStr = avail ? "Available" : "Taken";
      const statusColor = avail ? "color:#3fb950" : "color:#f85149";
      return `
        <div class="suggestion-card" data-domain="${escapeHtml(r.domain)}">
          <span class="suggestion-domain">${escapeHtml(r.domain)}</span>
          <span>
            <span style="${statusColor};font-size:0.85rem;margin-right:0.75rem">${statusStr}</span>
            <span class="suggestion-price">${priceStr}</span>
          </span>
        </div>`;
    });

  if (cards.length) {
    suggestionsList.innerHTML = cards.join("");
    // Click a suggestion to search it
    suggestionsList.querySelectorAll(".suggestion-card").forEach((card) => {
      card.addEventListener("click", () => {
        const d = card.dataset.domain;
        input.value = d;
        searchDomain(d);
      });
    });
  } else {
    suggestionsEl.classList.add("hidden");
  }
}

function setLoading(loading) {
  btn.disabled = loading;
  btn.innerHTML = loading ? '<span class="spinner"></span>Searching' : "Search";
}

function escapeHtml(str) {
  const div = document.createElement("div");
  div.textContent = str;
  return div.innerHTML;
}
