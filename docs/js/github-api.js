/**
 * GitHub REST API client for reading/writing repo files and triggering workflows.
 */
const GitHubAPI = (() => {
    const API_BASE = "https://api.github.com";

    function headers(pat) {
        const h = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        };
        if (pat) {
            h["Authorization"] = `Bearer ${pat}`;
        }
        return h;
    }

    async function fetchFile(owner, repo, branch, path, pat) {
        const url = `${API_BASE}/repos/${owner}/${repo}/contents/${path}?ref=${encodeURIComponent(branch)}`;
        const res = await fetch(url, { headers: headers(pat), cache: "no-store" });
        if (!res.ok) {
            const err = await res.json().catch(() => ({}));
            throw new Error(err.message || `Failed to fetch ${path} (${res.status})`);
        }
        const data = await res.json();
        const binary = atob(data.content.replace(/\n/g, ""));
        const bytes = Uint8Array.from(binary, c => c.charCodeAt(0));
        const decoded = new TextDecoder("utf-8").decode(bytes);
        return {
            content: JSON.parse(decoded),
            sha: data.sha,
        };
    }

    async function commitFile(owner, repo, branch, path, jsonContent, sha, message, pat) {
        if (!pat) {
            throw new Error("A GitHub Personal Access Token is required to save changes.");
        }
        const text = JSON.stringify(jsonContent, null, 2) + "\n";
        const bytes = new TextEncoder().encode(text);
        let binary = "";
        for (const b of bytes) {
            binary += String.fromCharCode(b);
        }
        const encoded = btoa(binary);

        const url = `${API_BASE}/repos/${owner}/${repo}/contents/${path}`;
        const res = await fetch(url, {
            method: "PUT",
            headers: {
                ...headers(pat),
                "Content-Type": "application/json",
            },
            body: JSON.stringify({
                message,
                content: encoded,
                sha,
                branch,
            }),
        });
        if (!res.ok) {
            const err = await res.json().catch(() => ({}));
            throw new Error(err.message || `Failed to commit ${path} (${res.status})`);
        }
        return res.json();
    }

    async function triggerWorkflow(owner, repo, branch, workflowFile, pat) {
        if (!pat) {
            throw new Error("A GitHub Personal Access Token is required to trigger runs.");
        }
        const url = `${API_BASE}/repos/${owner}/${repo}/actions/workflows/${workflowFile}/dispatches`;
        const res = await fetch(url, {
            method: "POST",
            headers: {
                ...headers(pat),
                "Content-Type": "application/json",
            },
            body: JSON.stringify({ ref: branch }),
        });
        if (!res.ok) {
            const err = await res.json().catch(() => ({}));
            throw new Error(err.message || `Failed to trigger workflow (${res.status})`);
        }
    }

    return { fetchFile, commitFile, triggerWorkflow };
})();
