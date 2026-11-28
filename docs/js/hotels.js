/**
 * Hotel list and search parameter management.
 */
const HotelManager = (() => {
    function renderHotels(hotelsConfig, onDelete) {
        const list = document.getElementById("hotel-list");
        const currency = (hotelsConfig.search_params && hotelsConfig.search_params.currency) || "ILS";
        const hotels = hotelsConfig.hotels || [];

        if (hotels.length === 0) {
            list.innerHTML = '<p class="empty-state">No hotels added yet.</p>';
            return;
        }

        list.innerHTML = "";
        hotels.forEach((hotel, index) => {
            const item = document.createElement("div");
            item.className = "hotel-item";
            const targetText = hotel.target_price != null
                ? `Target: ${Dashboard.formatPrice(hotel.target_price, currency)}`
                : "No target price";

            item.innerHTML = `
                <div class="hotel-item-info">
                    <span class="hotel-item-name">${Dashboard.escapeHtml(hotel.name)}</span>
                    <span class="hotel-item-meta">${Dashboard.escapeHtml(targetText)} · ${Dashboard.escapeHtml(hotel.url)}</span>
                </div>
                <div class="hotel-item-actions">
                    <button class="btn btn-danger" data-index="${index}">Delete</button>
                </div>
            `;
            item.querySelector("button").addEventListener("click", () => onDelete(index));
            list.appendChild(item);
        });
    }

    function populateSearchParams(searchParams) {
        if (!searchParams) return;
        document.getElementById("search-checkin").value = searchParams.checkin || "";
        document.getElementById("search-checkout").value = searchParams.checkout || "";
        document.getElementById("search-adults").value = searchParams.adults || 2;
        document.getElementById("search-rooms").value = searchParams.rooms || 1;
        document.getElementById("search-currency").value = searchParams.currency || "ILS";
    }

    return { renderHotels, populateSearchParams };
})();
