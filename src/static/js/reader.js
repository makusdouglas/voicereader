// Reader page logic

document.addEventListener("DOMContentLoaded", () => {
    const page = document.querySelector(".reader-page");
    const bookId = page.dataset.bookId;
    const textDisplay = document.getElementById("text-display");
    const sidebar = document.getElementById("chapter-sidebar");
    const playBtn = document.getElementById("play-btn");
    const prevBtn = document.getElementById("prev-seg");
    const nextBtn = document.getElementById("next-seg");
    const progressFill = document.getElementById("progress-fill");
    const speedSelect = document.getElementById("speed-select");

    let segments = [];
    let characters = [];
    let currentSegIdx = 0;
    let currentChapter = 0;
    let totalChapters = 0;
    let isPlaying = false;
    let audio = null;

    async function init() {
        const bookResp = await fetch(`/api/books/${bookId}`);
        const book = await bookResp.json();
        document.getElementById("book-title").textContent = book.title;
        totalChapters = book.total_chapters;

        // Load characters
        const charResp = await fetch(`/api/books/${bookId}/characters/`);
        characters = await charResp.json();

        // Load progress
        const progResp = await fetch(`/api/books/${bookId}/progress`);
        const prog = await progResp.json();
        currentChapter = prog.chapter_index;
        currentSegIdx = prog.segment_position;

        buildSidebar();
        await loadChapter(currentChapter);
    }

    function buildSidebar() {
        sidebar.innerHTML = "";
        for (let i = 0; i < totalChapters; i++) {
            const a = document.createElement("a");
            a.href = "#";
            a.textContent = `Chapter ${i + 1}`;
            a.className = i === currentChapter ? "active" : "";
            a.addEventListener("click", (e) => {
                e.preventDefault();
                currentChapter = i;
                currentSegIdx = 0;
                loadChapter(i);
                sidebar.querySelectorAll("a").forEach(el => el.classList.remove("active"));
                a.classList.add("active");
            });
            sidebar.appendChild(a);
        }
    }

    async function loadChapter(ch) {
        const resp = await fetch(`/api/books/${bookId}/segments?chapter=${ch}`);
        segments = await resp.json();
        renderSegments();
        updateProgress();
    }

    function renderSegments() {
        textDisplay.innerHTML = segments.map((s, i) => {
            const char = characters.find(c => c.id === s.character_id);
            const color = char ? char.color : "inherit";
            const active = i === currentSegIdx ? "active" : "";
            const prefix = s.segment_type === "dialogue" ? "\u201c" : "";
            const suffix = s.segment_type === "dialogue" ? "\u201d" : "";
            return `<div class="segment ${active}" data-idx="${i}" style="color:${color}">${prefix}${esc(s.text)}${suffix}</div>`;
        }).join("");
    }

    function updateProgress() {
        if (segments.length > 0) {
            progressFill.style.width = `${((currentSegIdx + 1) / segments.length) * 100}%`;
        }
        // Save progress
        fetch(`/api/books/${bookId}/progress`, {
            method: "PUT",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ chapter_index: currentChapter, segment_position: currentSegIdx }),
        });
    }

    async function playSegment(idx) {
        if (idx >= segments.length) {
            // Try next chapter
            if (currentChapter < totalChapters - 1) {
                currentChapter++;
                currentSegIdx = 0;
                await loadChapter(currentChapter);
                buildSidebar();
                await playSegment(0);
            } else {
                stopPlayback();
            }
            return;
        }

        currentSegIdx = idx;
        renderSegments();
        updateProgress();

        // Scroll active segment into view
        const activeEl = textDisplay.querySelector(".segment.active");
        if (activeEl) activeEl.scrollIntoView({ behavior: "smooth", block: "center" });

        const seg = segments[idx];
        try {
            if (audio) { audio.pause(); audio = null; }
            audio = new Audio(`/api/books/${bookId}/segments/${seg.id}/audio`);
            audio.playbackRate = parseFloat(speedSelect.value);
            audio.addEventListener("ended", () => {
                if (isPlaying) playSegment(idx + 1);
            });
            audio.addEventListener("error", () => {
                if (isPlaying) playSegment(idx + 1);
            });
            await audio.play();
        } catch (e) {
            console.error("Playback error:", e);
            if (isPlaying) playSegment(idx + 1);
        }
    }

    function stopPlayback() {
        isPlaying = false;
        if (audio) { audio.pause(); audio = null; }
        playBtn.innerHTML = "&#9654; Play";
    }

    playBtn.addEventListener("click", () => {
        if (isPlaying) {
            stopPlayback();
        } else {
            isPlaying = true;
            playBtn.innerHTML = "&#9646;&#9646; Pause";
            playSegment(currentSegIdx);
        }
    });

    prevBtn.addEventListener("click", () => {
        if (currentSegIdx > 0) {
            currentSegIdx--;
            if (isPlaying) playSegment(currentSegIdx);
            else { renderSegments(); updateProgress(); }
        }
    });

    nextBtn.addEventListener("click", () => {
        if (currentSegIdx < segments.length - 1) {
            currentSegIdx++;
            if (isPlaying) playSegment(currentSegIdx);
            else { renderSegments(); updateProgress(); }
        }
    });

    speedSelect.addEventListener("change", () => {
        if (audio) audio.playbackRate = parseFloat(speedSelect.value);
    });

    init();
});

function esc(s) {
    const d = document.createElement("div");
    d.textContent = s || "";
    return d.innerHTML;
}
