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
