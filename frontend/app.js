// TaskFlow frontend - vanilla JS, no framework

const API = "/api";
let token = localStorage.getItem("tf_token");
let user = JSON.parse(localStorage.getItem("tf_user") || "null");
let currentFilter = "all";

// --- Helpers ---
async function api(path, options = {}) {
    const headers = { "Content-Type": "application/json", ...(options.headers || {}) };
    if (token) headers["Authorization"] = `Bearer ${token}`;
    const res = await fetch(API + path, { ...options, headers });
    const body = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(body.error || `Request failed (${res.status})`);
    return body;
}

function $(id) { return document.getElementById(id); }

function showScreen(name) {
    $("auth-screen").classList.toggle("hidden", name !== "auth");
    $("main-screen").classList.toggle("hidden", name !== "main");
}

// --- Auth ---
function setSession(t, u) {
    token = t; user = u;
    localStorage.setItem("tf_token", t);
    localStorage.setItem("tf_user", JSON.stringify(u));
    $("username-display").textContent = u.username;
    showScreen("main");
    loadTasks();
    loadStats();
}

function clearSession() {
    token = null; user = null;
    localStorage.removeItem("tf_token");
    localStorage.removeItem("tf_user");
    showScreen("auth");
}

document.querySelectorAll(".tab").forEach(tab => {
    tab.addEventListener("click", () => {
        document.querySelectorAll(".tab").forEach(t => t.classList.remove("active"));
        document.querySelectorAll(".auth-form").forEach(f => f.classList.remove("active"));
        tab.classList.add("active");
        $(`${tab.dataset.tab}-form`).classList.add("active");
        $("auth-error").textContent = "";
    });
});

$("login-form").addEventListener("submit", async e => {
    e.preventDefault();
    try {
        const body = await api("/auth/login", {
            method: "POST",
            body: JSON.stringify({
                username: $("login-username").value,
                password: $("login-password").value
            })
        });
        setSession(body.token, body.user);
    } catch (err) {
        $("auth-error").textContent = err.message;
    }
});

$("register-form").addEventListener("submit", async e => {
    e.preventDefault();
    try {
        const body = await api("/auth/register", {
            method: "POST",
            body: JSON.stringify({
                username: $("register-username").value,
                email: $("register-email").value,
                password: $("register-password").value
            })
        });
        setSession(body.token, body.user);
    } catch (err) {
        $("auth-error").textContent = err.message;
    }
});

$("logout-btn").addEventListener("click", clearSession);

// --- Tasks ---
async function loadTasks() {
    try {
        const path = currentFilter === "all" ? "/tasks" : `/tasks?status=${currentFilter}`;
        const tasks = await api(path);
        renderTasks(tasks);
    } catch (err) {
        if (err.message.includes("401")) clearSession();
    }
}

async function loadStats() {
    try {
        const stats = await api("/tasks/stats");
        $("stats-bar").innerHTML = `
            <div class="stat"><div class="stat-value">${stats.total}</div><div class="stat-label">Total</div></div>
            <div class="stat"><div class="stat-value">${stats.by_status.pending}</div><div class="stat-label">Pending</div></div>
            <div class="stat"><div class="stat-value">${stats.by_status.completed}</div><div class="stat-label">Completed</div></div>
            <div class="stat"><div class="stat-value">${stats.completion_rate}%</div><div class="stat-label">Done Rate</div></div>
        `;
    } catch (err) {
        console.error(err);
    }
}

function renderTasks(tasks) {
    const list = $("task-list");
    if (!tasks.length) {
        list.innerHTML = `<div class="empty">No tasks yet. Add one above to get started.</div>`;
        return;
    }
    list.innerHTML = tasks.map(t => `
        <div class="task ${t.status === 'completed' ? 'completed' : ''}">
            <input type="checkbox" class="task-checkbox" data-id="${t.id}" ${t.status === 'completed' ? 'checked' : ''}>
            <div class="task-body">
                <div class="task-title">${escapeHtml(t.title)}</div>
                <div class="task-meta">
                    <span class="priority-badge priority-${t.priority}">${t.priority}</span>
                    ${t.due_date ? ` &middot; due ${new Date(t.due_date).toLocaleDateString()}` : ''}
                </div>
            </div>
            <button class="delete-btn" data-id="${t.id}" title="Delete">&times;</button>
        </div>
    `).join("");

    list.querySelectorAll(".task-checkbox").forEach(cb => {
        cb.addEventListener("change", async e => {
            const id = e.target.dataset.id;
            const status = e.target.checked ? "completed" : "pending";
            await api(`/tasks/${id}`, { method: "PATCH", body: JSON.stringify({ status }) });
            loadTasks(); loadStats();
        });
    });

    list.querySelectorAll(".delete-btn").forEach(btn => {
        btn.addEventListener("click", async e => {
            const id = e.target.dataset.id;
            await api(`/tasks/${id}`, { method: "DELETE" });
            loadTasks(); loadStats();
        });
    });
}

function escapeHtml(str) {
    const div = document.createElement("div");
    div.textContent = str;
    return div.innerHTML;
}

$("task-form").addEventListener("submit", async e => {
    e.preventDefault();
    const title = $("task-title").value.trim();
    const priority = $("task-priority").value;
    if (!title) return;

    await api("/tasks", { method: "POST", body: JSON.stringify({ title, priority }) });
    $("task-title").value = "";
    loadTasks(); loadStats();
});

document.querySelectorAll(".filter-btn").forEach(btn => {
    btn.addEventListener("click", () => {
        document.querySelectorAll(".filter-btn").forEach(b => b.classList.remove("active"));
        btn.classList.add("active");
        currentFilter = btn.dataset.filter;
        loadTasks();
    });
});

// --- Init ---
if (token && user) {
    $("username-display").textContent = user.username;
    showScreen("main");
    loadTasks();
    loadStats();
} else {
    showScreen("auth");
}
