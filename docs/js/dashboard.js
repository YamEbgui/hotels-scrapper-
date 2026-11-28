/**
 * Price table rendering and trend calculations.
 */
const Dashboard = (() => {
    const CURRENCY_SYMBOLS = {
        ILS: "₪",
        USD: "$",
        EUR: "€",
        GBP: "£",
    };

    function formatPrice(amount, currency) {
        if (amount === null || amount === undefined) return "—";
        const sym = CURRENCY_SYMBOLS[currency] || `${currency} `;
        return `${sym}${Number(amount).toLocaleString()}`;
    }

    function computeTrend(entry) {
        if (!entry || !entry.history || entry.history.length < 2) {
            return { text: "🆕 New", cls: "trend-flat" };
        }
        const curr = entry.history[entry.history.length - 1].price;
        const prev = entry.history[entry.history.length - 2].price;
        if (curr < prev) {
            const diff = prev - curr;
            const badge = curr <= entry.min_seen ? "🏆 Low! " : "";
            return { text: `${badge}🟢 ↓ -${diff.toLocaleString()}`, cls: "trend-drop" };
        }
        if (curr > prev) {
            return { text: `🔴 ↑ +${(curr - prev).toLocaleString()}`, cls: "trend-rise" };
        }
        return { text: "⚪ →", cls: "trend-flat" };
    }

    function renderTable(hotelsConfig, historyData, discount = 0.15) {
        const tbody = document.getElementById("price-table-body");
        const currency = (hotelsConfig.search_params && hotelsConfig.search_params.currency) || "ILS";
        const hotels = hotelsConfig.hotels || [];

        if (hotels.length === 0) {
            tbody.innerHTML = '<tr><td colspan="7" class="empty-state">No hotels configured yet.</td></tr>';
            return;
        }

        tbody.innerHTML = "";
        for (const hotel of hotels) {
            const entry = historyData[hotel.name];
            const lastPrice = entry ? entry.last_price : null;
            const geniusPrice = lastPrice !== null ? Math.round(lastPrice * (1 - discount)) : null;
            const minSeen = entry ? entry.min_seen : null;
            const trend = entry ? computeTrend(entry) : { text: "⚪ N/A", cls: "trend-flat" };
            const lastUpdated = entry && entry.history && entry.history.length > 0
                ? new Date(entry.history[entry.history.length - 1].timestamp).toLocaleString()
                : "—";

            const tr = document.createElement("tr");
            tr.innerHTML = `
                <td><a href="${hotel.url}" target="_blank" rel="noopener">${escapeHtml(hotel.name)}</a></td>
                <td><strong>${formatPrice(lastPrice, currency)}</strong></td>
                <td>${formatPrice(geniusPrice, currency)}</td>
                <td>${formatPrice(minSeen, currency)}</td>
                <td>${formatPrice(hotel.target_price, currency)}</td>
                <td class="${trend.cls}">${trend.text}</td>
                <td>${escapeHtml(lastUpdated)}</td>
            `;
            tbody.appendChild(tr);
        }
    }

    function escapeHtml(str) {
        return String(str)
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;")
            .replace(/"/g, "&quot;");
    }

    return { renderTable, formatPrice, escapeHtml };
})();
