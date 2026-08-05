/**
 * Trilho Column Title Inline Editing Module
 * Handles inline click-to-edit form toggles for Kanban column titles.
 */

// Track column dragging state to prevent accidental click-to-edit triggering
window.isColumnDragging = false;

function enableColumnTitleEdit(spanEl, evt) {
    if (window.isColumnDragging) return;

    const container = spanEl.closest('.column-header');
    if (!container) return;

    const formEl = container.querySelector('.column-title-form');
    const inputEl = container.querySelector('.column-title-input');

    if (formEl && inputEl) {
        spanEl.classList.add('hidden');
        formEl.classList.remove('hidden');
        inputEl.focus();
        inputEl.select();
    }
}

function cancelColumnTitleEdit(inputEl) {
    const container = inputEl.closest('.column-header');
    if (!container) return;

    const spanEl = container.querySelector('.column-title-text');
    const formEl = container.querySelector('.column-title-form');

    if (inputEl.value.trim() !== "" && inputEl.value.trim() !== inputEl.defaultValue.trim()) {
        formEl.submit();
        return;
    }

    inputEl.value = inputEl.defaultValue;
    if (formEl && spanEl) {
        formEl.classList.add('hidden');
        spanEl.classList.remove('hidden');
    }
}
