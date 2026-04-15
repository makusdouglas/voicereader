// Library page logic

document.addEventListener("DOMContentLoaded", () => {
    const grid = document.getElementById("books-grid");
    const importBtn = document.getElementById("import-btn");
    const modal = document.getElementById("upload-modal");
    const cancelBtn = document.getElementById("cancel-upload");
    const form = document.getElementById("upload-form");

    importBtn.addEventListener("click", () => modal.classList.remove("hidden"));
    cancelBtn.addEventListener("click", () => modal.classList.add("hidden"));

    form.addEventListener("submit", async (e) => {
        e.preventDefault();
        const fd = new FormData(form);
        const resp = await fetch("/api/books/upload", { method: "POST", body: fd });
        if (resp.ok) {
            modal.classList.add("hidden");
            form.reset();
            loadBooks();
        } else {
            const err = await resp.json();
            alert(err.detail || "Upload failed");
        }
    });

    async function loadBooks() {
        const resp = await fetch("/api/books/");
        const books = await resp.json();

        if (books.length === 0) {
            grid.innerHTML = '<p style="color:var(--text-muted)">No books yet. Import one to get started.</p>';
            return;
        }

        grid.innerHTML = books.map(b => `
            <div class="book-card">
                <h3>${esc(b.title)}</h3>
                <div class="author">${esc(b.author || "Unknown author")}</div>
                <div class="meta">
                    ${b.format.toUpperCase()} &middot; ${b.total_chapters} chapters
                    <span class="status-badge status-${b.parsing_status}">${b.parsing_status}</span>
                </div>
                <div class="actions">
                    <a href="/book/${b.id}/config" class="btn">Configure</a>
                    <a href="/book/${b.id}/read" class="btn btn-primary">Read</a>
                    <button class="btn" onclick="deleteBook(${b.id})">Delete</button>
                </div>
            </div>
        `).join("");
    }

    window.deleteBook = async (id) => {
        if (!confirm("Delete this book?")) return;
        await fetch(`/api/books/${id}`, { method: "DELETE" });
        loadBooks();
    };

    loadBooks();
});

function esc(s) {
    const d = document.createElement("div");
    d.textContent = s;
    return d.innerHTML;
}
