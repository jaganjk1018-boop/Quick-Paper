"use strict";

const state = {
  notes: [],
  selectedColor: "default",
  editColor: "default",
  searchQuery: "",
};

const els = {
  form: document.getElementById("note-form"),
  composerCard: document.querySelector(".composer-card"),
  titleInput: document.getElementById("note-title"),
  contentInput: document.getElementById("note-content"),
  saveBtn: document.getElementById("save-btn"),
  formError: document.getElementById("form-error"),
  searchInput: document.getElementById("search-input"),
  notesGrid: document.getElementById("notes-grid"),
  emptyState: document.getElementById("empty-state"),
  emptyTitle: document.getElementById("empty-title"),
  emptySubtitle: document.getElementById("empty-subtitle"),
  noteCount: document.getElementById("note-count"),
  apiStatus: document.getElementById("api-status"),
  apiStatusText: document.getElementById("api-status-text"),
  editDialog: document.getElementById("edit-dialog"),
  editForm: document.getElementById("edit-form"),
  editId: document.getElementById("edit-note-id"),
  editTitle: document.getElementById("edit-title"),
  editContent: document.getElementById("edit-content"),
  editError: document.getElementById("edit-error"),
  editColorPicker: document.getElementById("edit-color-picker"),
  closeDialogBtn: document.getElementById("close-dialog-btn"),
  cancelEditBtn: document.getElementById("cancel-edit-btn"),
};

function setStatus(text, mode = "ok") {
  els.apiStatus.classList.remove("is-busy", "is-error");
  if (mode === "busy") {
    els.apiStatus.classList.add("is-busy");
  } else if (mode === "error") {
    els.apiStatus.classList.add("is-error");
  }
  els.apiStatusText.textContent = text;
}

async function apiRequest(url, options = {}) {
  const method = (options.method || "GET").toUpperCase();
  const displayPath = url.split("?")[0];
  setStatus(`${method} ${displayPath}...`, "busy");

  const headers = { ...(options.headers || {}) };
  if (options.body && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }

  const response = await fetch(url, { ...options, headers });
  const data = await response.json().catch(() => ({}));

  if (!response.ok) {
    setStatus(`${method} ${displayPath} -> ${response.status}`, "error");
    throw new Error(data.error || `Request failed (${response.status})`);
  }

  setStatus(`${method} ${displayPath} -> ${response.status}`, "ok");
  return data;
}

function formatTimestamp(isoString) {
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) {
    return "";
  }
  return new Intl.DateTimeFormat(undefined, {
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit",
  }).format(date);
}

function updateColorPickerUI(container, activeColor) {
  const swatches = container.querySelectorAll(".swatch");
  swatches.forEach((btn) => {
    const isMatch = btn.dataset.color === activeColor;
    btn.classList.toggle("active", isMatch);
    btn.setAttribute("aria-checked", String(isMatch));
  });
}

function renderNotes() {
  els.notesGrid.innerHTML = "";
  const count = state.notes.length;
  els.noteCount.textContent = `${count} ${count === 1 ? "note" : "notes"}`;

  if (count === 0) {
    els.emptyState.hidden = false;
    if (state.searchQuery) {
      els.emptyTitle.textContent = "No matching notes";
      els.emptySubtitle.textContent = `Nothing matched "${state.searchQuery}".`;
    } else {
      els.emptyTitle.textContent = "No notes yet";
      els.emptySubtitle.textContent = "Type something above and click Save Note to store it in the database.";
    }
    return;
  }

  els.emptyState.hidden = true;
  const fragment = document.createDocumentFragment();

  state.notes.forEach((note) => {
    const card = document.createElement("article");
    card.className = `note-card${note.pinned ? " is-pinned" : ""}`;
    card.dataset.color = note.color || "default";
    card.dataset.id = String(note.id);

    if (note.title || note.pinned) {
      const head = document.createElement("div");
      head.className = "note-card-head";

      const titleEl = document.createElement("h3");
      titleEl.className = "note-title";
      titleEl.textContent = note.title || "Untitled";
      head.appendChild(titleEl);

      if (note.pinned) {
        const pinTag = document.createElement("span");
        pinTag.className = "note-pin-tag";
        pinTag.textContent = "Pinned";
        head.appendChild(pinTag);
      }
      card.appendChild(head);
    }

    const body = document.createElement("p");
    body.className = "note-body";
    body.textContent = note.content;
    card.appendChild(body);

    const footer = document.createElement("div");
    footer.className = "note-footer";

    const time = document.createElement("time");
    time.className = "note-time";
    time.dateTime = note.updated_at;
    time.textContent = formatTimestamp(note.updated_at);
    footer.appendChild(time);

    const actions = document.createElement("div");
    actions.className = "note-actions";

    const pinBtn = document.createElement("button");
    pinBtn.type = "button";
    pinBtn.className = `icon-btn${note.pinned ? " is-active" : ""}`;
    pinBtn.textContent = note.pinned ? "Unpin" : "Pin";
    pinBtn.addEventListener("click", () => togglePin(note));

    const editBtn = document.createElement("button");
    editBtn.type = "button";
    editBtn.className = "icon-btn";
    editBtn.textContent = "Edit";
    editBtn.addEventListener("click", () => openEditModal(note));

    const deleteBtn = document.createElement("button");
    deleteBtn.type = "button";
    deleteBtn.className = "icon-btn is-danger";
    deleteBtn.textContent = "Delete";
    deleteBtn.addEventListener("click", () => deleteNote(note.id));

    actions.append(pinBtn, editBtn, deleteBtn);
    footer.appendChild(actions);
    card.appendChild(footer);

    fragment.appendChild(card);
  });

  els.notesGrid.appendChild(fragment);
}

async function fetchNotes() {
  const queryParam = state.searchQuery
    ? `?q=${encodeURIComponent(state.searchQuery)}`
    : "";

  try {
    const data = await apiRequest(`/api/notes${queryParam}`);
    state.notes = data.notes || [];
    renderNotes();
  } catch (err) {
    els.formError.textContent = err.message;
  }
}

async function handleCreateNote(event) {
  event.preventDefault();
  els.formError.textContent = "";

  const title = els.titleInput.value.trim();
  const content = els.contentInput.value.trim();

  if (!content) {
    els.formError.textContent = "Please write a note before saving.";
    els.contentInput.focus();
    return;
  }

  els.saveBtn.disabled = true;

  try {
    await apiRequest("/api/notes", {
      method: "POST",
      body: JSON.stringify({
        title,
        content,
        color: state.selectedColor,
      }),
    });

    els.titleInput.value = "";
    els.contentInput.value = "";
    els.contentInput.style.height = "";
    await fetchNotes();
    els.contentInput.focus();
  } catch (err) {
    els.formError.textContent = err.message;
  } finally {
    els.saveBtn.disabled = false;
  }
}

async function togglePin(note) {
  try {
    await apiRequest(`/api/notes/${note.id}`, {
      method: "PATCH",
      body: JSON.stringify({ pinned: !note.pinned }),
    });
    await fetchNotes();
  } catch (err) {
    els.formError.textContent = err.message;
  }
}

async function deleteNote(noteId) {
  try {
    await apiRequest(`/api/notes/${noteId}`, {
      method: "DELETE",
    });
    state.notes = state.notes.filter((n) => n.id !== noteId);
    renderNotes();
  } catch (err) {
    els.formError.textContent = err.message;
  }
}

function openEditModal(note) {
  els.editError.textContent = "";
  els.editId.value = String(note.id);
  els.editTitle.value = note.title || "";
  els.editContent.value = note.content || "";
  state.editColor = note.color || "default";
  updateColorPickerUI(els.editColorPicker, state.editColor);
  els.editDialog.showModal();
  els.editContent.focus();
}

async function handleUpdateNote(event) {
  event.preventDefault();
  els.editError.textContent = "";

  const noteId = Number(els.editId.value);
  const title = els.editTitle.value.trim();
  const content = els.editContent.value.trim();

  if (!content) {
    els.editError.textContent = "Note content cannot be empty.";
    els.editContent.focus();
    return;
  }

  try {
    await apiRequest(`/api/notes/${noteId}`, {
      method: "PATCH",
      body: JSON.stringify({
        title,
        content,
        color: state.editColor,
      }),
    });
    els.editDialog.close();
    await fetchNotes();
  } catch (err) {
    els.editError.textContent = err.message;
  }
}

// Composer color selection
document.querySelector(".composer-card .color-picker").addEventListener("click", (event) => {
  const swatch = event.target.closest(".swatch");
  if (!swatch) return;
  state.selectedColor = swatch.dataset.color;
  els.composerCard.dataset.color = state.selectedColor;
  updateColorPickerUI(event.currentTarget, state.selectedColor);
});

// Edit dialog color selection
els.editColorPicker.addEventListener("click", (event) => {
  const swatch = event.target.closest(".swatch");
  if (!swatch) return;
  state.editColor = swatch.dataset.color;
  updateColorPickerUI(els.editColorPicker, state.editColor);
});

// Auto-resize composer textarea
els.contentInput.addEventListener("input", () => {
  els.formError.textContent = "";
  els.contentInput.style.height = "auto";
  els.contentInput.style.height = `${Math.min(els.contentInput.scrollHeight, 260)}px`;
});

// Keyboard shortcut: Ctrl/Cmd + Enter to save
els.contentInput.addEventListener("keydown", (event) => {
  if ((event.ctrlKey || event.metaKey) && event.key === "Enter") {
    event.preventDefault();
    els.form.requestSubmit();
  }
});

// Debounced search
let searchTimer = null;
els.searchInput.addEventListener("input", () => {
  clearTimeout(searchTimer);
  searchTimer = setTimeout(() => {
    state.searchQuery = els.searchInput.value.trim();
    fetchNotes();
  }, 180);
});

els.form.addEventListener("submit", handleCreateNote);
els.editForm.addEventListener("submit", handleUpdateNote);
els.closeDialogBtn.addEventListener("click", () => els.editDialog.close());
els.cancelEditBtn.addEventListener("click", () => els.editDialog.close());

fetchNotes();

