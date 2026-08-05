/**
 * Trilho Sidebar & Responsive Drawer Module
 * Manages desktop sidebar contraction state (localStorage) and mobile off-canvas drawer toggle.
 */

function toggleSidebar(forceClose = false) {
    const sidebar = document.getElementById('main-sidebar');
    const backdrop = document.getElementById('sidebar-backdrop');
    const toggleIcon = document.getElementById('sidebar-toggle-icon');
    if (!sidebar) return;

    const isMobile = window.innerWidth < 768;

    if (isMobile) {
        if (forceClose || sidebar.classList.contains('translate-x-0')) {
            sidebar.classList.remove('translate-x-0');
            sidebar.classList.add('-translate-x-full');
            if (backdrop) backdrop.classList.add('hidden');
        } else {
            sidebar.classList.remove('-translate-x-full');
            sidebar.classList.add('translate-x-0');
            if (backdrop) backdrop.classList.remove('hidden');
        }
    } else {
        // Desktop Contracting Toggle
        sidebar.classList.toggle('sidebar-contracted');
        const isContracted = sidebar.classList.contains('sidebar-contracted');
        if (toggleIcon) {
            toggleIcon.setAttribute('data-lucide', isContracted ? 'panel-left-open' : 'panel-left-close');
            if (typeof lucide !== 'undefined') {
                lucide.createIcons();
            }
        }
        localStorage.setItem('sidebar_contracted', isContracted ? 'true' : 'false');
    }
}

// Restore sidebar contracted state on initial page load
document.addEventListener("DOMContentLoaded", function () {
    if (window.innerWidth >= 768 && localStorage.getItem('sidebar_contracted') === 'true') {
        const sidebar = document.getElementById('main-sidebar');
        if (sidebar) {
            sidebar.classList.add('sidebar-contracted');
            const toggleIcon = document.getElementById('sidebar-toggle-icon');
            if (toggleIcon) {
                toggleIcon.setAttribute('data-lucide', 'panel-left-open');
                if (typeof lucide !== 'undefined') {
                    lucide.createIcons();
                }
            }
        }
    }
});
