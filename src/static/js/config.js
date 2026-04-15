// Config page logic

document.addEventListener("DOMContentLoaded", () => {
    const page = document.querySelector(".config-page");
    const bookId = page.dataset.bookId;
    const charList = document.getElementById("characters-list");
    const segList = document.getElementById("segments-list");
    const addBtn = document.getElementById("add-character-btn");
    const chapterLabel = document.getElementById("chapter-label");
    const prevCh = document.getElementById("prev-ch");
    const nextCh = document.getElementById("next-ch");

    let voices = [];
    let characters = [];
    let currentChapter = 0;
    let totalChapters = 0;

    async function init() {
        // Load book info
        const bookResp = await fetch(`/api/books/${bookId}`);
        const book = await bookResp.json();
        document.getElementById("book-title").textContent = book.title;
        totalChapters = book.total_chapters;

        // Load voices
        const vResp = await fetch("/api/voices/?language=en");
        voices = await vResp.json();

        await loadCharacters();
        await loadSegments();
    }

    async function loadCharacters() {
        const resp = await fetch(`/api/books/${bookId}/characters/`);
        characters = await resp.json();

        charList.innerHTML = characters.map(c => `
            <div class="character-row">
                <input type="color" class="char-color" value="${c.color || '#888888'}"
                       onchange="updateChar(${c.id}, {color: this.value})">
                <span class="char-name">${esc(c.name)}${c.is_narrator ? ' (Narrator)' : ''}</span>
                <select onchange="updateChar(${c.id}, {voice_id: this.value})">
                    <option value="">-- Select voice --</option>
                    ${voices.map(v => `<option value="${v.id}" ${v.id === c.voice_id ? 'selected' : ''}>${v.name}</option>`).join("")}
                </select>
                <button class="btn" onclick="previewVoice('${c.voice_id || ''}')">Preview</button>
                ${!c.is_narrator ? `<button class="btn" onclick="deleteChar(${c.id})">X</button>` : ''}
            </div>
        `).join("");
    }

    async function loadSegments() {
        chapterLabel.textContent = `Chapter ${currentChapter + 1}`;
        const resp = await fetch(`/api/books/${bookId}/segments?chapter=${currentChapter}`);
        const segments = await resp.json();

        segList.innerHTML = segments.map(s => {
            const char = characters.find(c => c.id === s.character_id);
            const color = char ? char.color : 'transparent';
            const speaker = char ? char.name : (s.segment_type === 'dialogue' ? 'Unassigned' : '');
            return `
                <div class="segment ${s.segment_type}"
                     style="border-left-color: ${color}"
                     ${s.segment_type === 'dialogue' ? `onclick="assignSegment(${s.id})"` : ''}>
                    ${speaker ? `<div class="speaker-tag">${esc(speaker)}</div>` : ''}
                    ${s.segment_type === 'dialogue' ? '&ldquo;' : ''}${esc(s.text)}${s.segment_type === 'dialogue' ? '&rdquo;' : ''}
                </div>
            `;
        }).join("");
    }

    prevCh.addEventListener("click", () => {
        if (currentChapter > 0) { currentChapter--; loadSegments(); }
    });
    nextCh.addEventListener("click", () => {
        if (currentChapter < totalChapters - 1) { currentChapter++; loadSegments(); }
    });

    addBtn.addEventListener("click", async () => {
        const name = prompt("Character name:");
        if (!name) return;
        await fetch(`/api/books/${bookId}/characters/?name=${encodeURIComponent(name)}`, { method: "POST" });
        await loadCharacters();
    });

    window.updateChar = async (charId, data) => {
        await fetch(`/api/books/${bookId}/characters/${charId}`, {
            method: "PATCH",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(data),
        });
        await loadCharacters();
        await loadSegments();
    };

    window.deleteChar = async (charId) => {
        if (!confirm("Delete this character?")) return;
        await fetch(`/api/books/${bookId}/characters/${charId}`, { method: "DELETE" });
        await loadCharacters();
        await loadSegments();
    };

    window.previewVoice = (voiceId) => {
        if (!voiceId) { alert("Select a voice first"); return; }
        const audio = new Audio(`/api/voices/preview/${voiceId}`);
        audio.play();
    };

    window.assignSegment = async (segId) => {
        if (characters.length <= 1) { alert("Add characters first"); return; }
        const nonNarrator = characters.filter(c => !c.is_narrator);
        const name = prompt("Assign to character:\n" + nonNarrator.map((c, i) => `${i + 1}. ${c.name}`).join("\n") + "\n\nEnter number:");
        const idx = parseInt(name) - 1;
        if (isNaN(idx) || idx < 0 || idx >= nonNarrator.length) return;

        await fetch(`/api/books/${bookId}/characters/assign-segment?segment_id=${segId}&character_id=${nonNarrator[idx].id}`, { method: "POST" });
        await loadSegments();
    };

    init();
});

function esc(s) {
    const d = document.createElement("div");
    d.textContent = s || "";
    return d.innerHTML;
}
