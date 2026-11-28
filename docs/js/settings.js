/**
 * Settings management backed by localStorage.
 */
const SettingsManager = (() => {
    const STORAGE_KEY = "hotel_tracker_settings";

    function inferRepoFromLocation() {
        const host = window.location.hostname;
        const pathParts = window.location.pathname.split("/").filter(Boolean);
        if (host.endsWith(".github.io") && pathParts.length > 0) {
            return {
                owner: host.replace(".github.io", ""),
                repo: pathParts[0],
            };
        }
        return { owner: "", repo: "" };
    }

    function load() {
        const raw = localStorage.getItem(STORAGE_KEY);
        const inferred = inferRepoFromLocation();
        if (!raw) {
            return {
                pat: "",
                owner: inferred.owner,
                repo: inferred.repo,
                branch: "main",
            };
        }
        try {
            const parsed = JSON.parse(raw);
            return {
                pat: parsed.pat || "",
                owner: parsed.owner || inferred.owner,
                repo: parsed.repo || inferred.repo,
                branch: parsed.branch || "main",
            };
        } catch {
            return { pat: "", owner: inferred.owner, repo: inferred.repo, branch: "main" };
        }
    }

    function save(settings) {
        localStorage.setItem(STORAGE_KEY, JSON.stringify(settings));
    }

    return { load, save };
})();
