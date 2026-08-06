/**
 * Trilho Core UI Helper Module
 * Handles icon re-rendering, save status toast notifications, and global HTMX event listeners.
 */

// Initialize Lucide Icons on initial DOM load
document.addEventListener("DOMContentLoaded", function () {
    if (typeof lucide !== 'undefined') {
        lucide.createIcons();
    }
});

// Toast Status Feedback Helper
function showSaveStatus(message) {
    const toast = document.getElementById('save-status-toast');
    const text = document.getElementById('save-status-text');
    if (toast && text) {
        text.textContent = message || 'Saved to DB';
        toast.classList.remove('opacity-0');
        toast.classList.add('opacity-100');
        setTimeout(() => {
            toast.classList.remove('opacity-100');
            toast.classList.add('opacity-0');
        }, 2000);
    }
}

// Trigger icon re-rendering after HTMX dynamic swaps
document.addEventListener("htmx:afterSwap", function () {
    if (typeof lucide !== 'undefined') {
        lucide.createIcons();
    }
});

// Global HTMX response redirect handling and save notifications
document.addEventListener("htmx:beforeOnLoad", function (evt) {
    if (evt.detail && evt.detail.xhr && evt.detail.xhr.status === 200) {
        showSaveStatus("Saved to DB");
    }
});

/**
 * Global Submit Button & HTMX Request Loading & Double-Click Guard
 * Protects ALL form submissions and standalone HTMX button requests against duplicate clicks.
 */

// 1. Form Submit Handler (covers standard forms and form-based HTMX requests)
document.addEventListener("submit", function (evt) {
    const form = evt.target;
    if (!form || form.tagName !== "FORM") return;

    // Block duplicate form submissions
    if (form.dataset.submitting === "true") {
        evt.preventDefault();
        evt.stopPropagation();
        return false;
    }

    form.dataset.submitting = "true";

    const submitBtn = evt.submitter || form.querySelector('button[type="submit"], input[type="submit"]');
    const allButtons = form.querySelectorAll('button, input[type="submit"]');

    allButtons.forEach(btn => {
        btn.disabled = true;
    });

    if (submitBtn) {
        submitBtn.classList.add("submitting");
        applyButtonLoadingState(submitBtn);
    }
}, true);

// 2. Global HTMX Request Handler (covers standalone buttons with hx-get, hx-post, hx-delete, etc.)
document.addEventListener("htmx:beforeRequest", function (evt) {
    const elt = evt.detail ? evt.detail.elt : null;
    if (!elt) return;

    const btn = elt.tagName === "BUTTON" ? elt : elt.closest("button");
    if (btn) {
        if (btn.dataset.submitting === "true") {
            evt.preventDefault();
            return false;
        }
        btn.dataset.submitting = "true";
        btn.disabled = true;
        btn.classList.add("submitting");
        applyButtonLoadingState(btn);
    }
});

// Helper to apply loading spinner & text if data-loading attribute is present
function applyButtonLoadingState(btn) {
    const loadingText = btn.dataset.loading;
    if (loadingText !== undefined && !btn.dataset.originalContent) {
        btn.dataset.originalContent = btn.innerHTML;
        const textToDisplay = (loadingText && loadingText !== "true") ? loadingText : "Loading...";
        btn.innerHTML = `<svg class="animate-spin h-4 w-4 text-current inline-block shrink-0" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24"><circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle><path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path></svg><span>${textToDisplay}</span>`;
    }
}

// 3. Reset Handler on Request Completion / Error
function resetFormSubmitting(evt) {
    const elt = evt.detail ? evt.detail.elt : null;
    if (!elt) return;

    const form = elt.closest("form");
    if (form) {
        form.dataset.submitting = "false";
        const buttons = form.querySelectorAll('button, input[type="submit"]');
        buttons.forEach(btn => restoreButtonState(btn));
    }

    const btn = elt.tagName === "BUTTON" ? elt : elt.closest("button");
    if (btn) {
        restoreButtonState(btn);
    }

    if (typeof lucide !== 'undefined') {
        lucide.createIcons();
    }
}

function restoreButtonState(btn) {
    btn.dataset.submitting = "false";
    btn.disabled = false;
    btn.classList.remove("submitting");
    if (btn.dataset.originalContent !== undefined) {
        btn.innerHTML = btn.dataset.originalContent;
        delete btn.dataset.originalContent;
    }
}

document.addEventListener("htmx:afterRequest", resetFormSubmitting);
document.addEventListener("htmx:responseError", resetFormSubmitting);


