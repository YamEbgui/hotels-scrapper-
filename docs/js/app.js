/**
 * Main application controller for the GitHub Pages dashboard.
 */
(() => {
    let settings = SettingsManager.load();
    let hotelsFile = { content: { search_params: {}, hotels: [] }, sha: null };
    let historyData = {};

    function showStatus(msg, type = "info") {
        const banner = document.getElementById("connection-status");
        const msgEl = document.getElementById("status-message");
        banner.className = `status-banner ${type}`;
        msgEl.textContent = msg;
        banner.classList.remove("hidden");
    }

    function hideStatus() {
        document.getElementById("connection-status").classList.add("hidden");
    }

    function updateFooterLink() {
        const link = document.getElementById("actions-link");
        if (settings.owner && settings.repo) {
            link.href = `https://github.com/${settings.owner}/${settings.repo}/actions`;
        }
    }

    function populateChartSelect() {
        const select = document.getElementById("chart-hotel-select");
        const currentVal = select.value;
        select.innerHTML = '<option value="">Select a hotel...</option>';
        for (const hotel of hotelsFile.content.hotels || []) {
            const opt = document.createElement("option");
            opt.value = hotel.name;
            opt.textContent = hotel.name;
            select.appendChild(opt);
        }
        if (currentVal && historyData[currentVal]) {
            select.value = currentVal;
        } else if (hotelsFile.content.hotels && hotelsFile.content.hotels.length > 0) {
            select.value = hotelsFile.content.hotels[0].name;
        }
        renderSelectedChart();
    }

    function renderSelectedChart() {
        const hotelName = document.getElementById("chart-hotel-select").value;
        const currency = (hotelsFile.content.search_params && hotelsFile.content.search_params.currency) || "ILS";
        PriceChart.render(hotelName, historyData[hotelName], currency);
    }

    async function loadAllData() {
        updateFooterLink();
        if (!settings.owner || !settings.repo) {
            showStatus("Please configure your GitHub repository owner and name in Settings (⚙️).", "info");
            return;
        }

        showStatus("Loading data from GitHub...", "info");
        try {
            const [hotelsRes, historyRes] = await Promise.all([
                GitHubAPI.fetchFile(settings.owner, settings.repo, settings.branch, "config/hotels.json", settings.pat),
                GitHubAPI.fetchFile(settings.owner, settings.repo, settings.branch, "data/prices_history.json", settings.pat),
            ]);
            hotelsFile = hotelsRes;
            historyData = historyRes.content || {};

            Dashboard.renderTable(hotelsFile.content, historyData);
            HotelManager.renderHotels(hotelsFile.content, handleDeleteHotel);
            HotelManager.populateSearchParams(hotelsFile.content.search_params);
            populateChartSelect();
            hideStatus();
        } catch (err) {
            showStatus(`Error loading data: ${err.message}`, "error");
        }
    }

    async function saveHotelsConfig(commitMessage) {
        showStatus("Saving changes to GitHub...", "info");
        try {
            const res = await GitHubAPI.commitFile(
                settings.owner,
                settings.repo,
                settings.branch,
                "config/hotels.json",
                hotelsFile.content,
                hotelsFile.sha,
                commitMessage,
                settings.pat
            );
            hotelsFile.sha = res.content.sha;
            Dashboard.renderTable(hotelsFile.content, historyData);
            HotelManager.renderHotels(hotelsFile.content, handleDeleteHotel);
            populateChartSelect();
            showStatus("Saved to GitHub!", "success");
        } catch (err) {
            showStatus(`Failed to save: ${err.message}`, "error");
        }
    }

    async function handleDeleteHotel(index) {
        const removed = hotelsFile.content.hotels.splice(index, 1)[0];
        await saveHotelsConfig(`Remove hotel: ${removed.name}`);
    }

    // Event Listeners
    document.getElementById("btn-refresh").addEventListener("click", loadAllData);

    document.getElementById("btn-run").addEventListener("click", async () => {
        showStatus("Triggering scraper workflow...", "info");
        try {
            await GitHubAPI.triggerWorkflow(
                settings.owner,
                settings.repo,
                settings.branch,
                "scrape.yml",
                settings.pat
            );
            showStatus("Scraper workflow triggered! Check GitHub Actions for progress.", "success");
        } catch (err) {
            showStatus(`Failed to trigger workflow: ${err.message}`, "error");
        }
    });

    document.getElementById("chart-hotel-select").addEventListener("change", renderSelectedChart);

    document.getElementById("hotel-form").addEventListener("submit", async (e) => {
        e.preventDefault();
        const name = document.getElementById("hotel-name").value.trim();
        const url = document.getElementById("hotel-url").value.trim();
        const targetRaw = document.getElementById("hotel-target").value.trim();
        const target_price = targetRaw ? parseInt(targetRaw, 10) : null;

        if (!name || !url) return;
        hotelsFile.content.hotels = hotelsFile.content.hotels || [];
        hotelsFile.content.hotels.push({ name, url, target_price });
        e.target.reset();
        await saveHotelsConfig(`Add hotel: ${name}`);
    });

    document.getElementById("search-form").addEventListener("submit", async (e) => {
        e.preventDefault();
        hotelsFile.content.search_params = {
            checkin: document.getElementById("search-checkin").value,
            checkout: document.getElementById("search-checkout").value,
            adults: parseInt(document.getElementById("search-adults").value, 10) || 2,
            rooms: parseInt(document.getElementById("search-rooms").value, 10) || 1,
            currency: document.getElementById("search-currency").value,
        };
        await saveHotelsConfig("Update search parameters");
    });

    // Settings Modal
    const modal = document.getElementById("settings-modal");
    document.getElementById("btn-settings").addEventListener("click", () => {
        document.getElementById("input-pat").value = settings.pat;
        document.getElementById("input-owner").value = settings.owner;
        document.getElementById("input-repo").value = settings.repo;
        document.getElementById("input-branch").value = settings.branch;
        modal.classList.remove("hidden");
    });

    document.getElementById("btn-cancel-settings").addEventListener("click", () => {
        modal.classList.add("hidden");
    });

    document.getElementById("btn-save-settings").addEventListener("click", () => {
        settings = {
            pat: document.getElementById("input-pat").value.trim(),
            owner: document.getElementById("input-owner").value.trim(),
            repo: document.getElementById("input-repo").value.trim(),
            branch: document.getElementById("input-branch").value.trim() || "main",
        };
        SettingsManager.save(settings);
        modal.classList.add("hidden");
        loadAllData();
    });

    // Initial load
    loadAllData();
})();
