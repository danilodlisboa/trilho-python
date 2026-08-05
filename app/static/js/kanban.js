/**
 * Trilho Kanban Interactive Board Module
 * Manages Sortable.js drag-and-drop reordering (columns & cards), drag-to-scroll canvas panning,
 * and per-board scroll position preservation across HTMX swaps and page updates.
 */

// Prevent syntax errors if script is evaluated multiple times by HTMX swaps
(function () {
    if (window.trilhoKanbanModuleLoaded) return;
    window.trilhoKanbanModuleLoaded = true;

    // Initialize Sortable.js Drag & Drop on Kanban Columns and Cards
    function initSortable() {
        if (typeof Sortable === 'undefined') return;

        // 1. Column Drag & Drop (Horizontal)
        const container = document.getElementById('columns-container');
        if (container) {
            if (Sortable.get(container)) {
                Sortable.get(container).destroy();
            }
            new Sortable(container, {
                group: 'kanban-columns',
                draggable: '.column-item',
                handle: '.column-header',
                filter: '.cards-list, button, input, select, textarea, a, .column-title-form',
                preventOnFilter: false,
                animation: 150,
                direction: 'horizontal',
                ghostClass: 'opacity-40',
                dragClass: 'scale-105',
                onStart: function () {
                    window.isColumnDragging = true;
                },
                onEnd: function (evt) {
                    setTimeout(() => {
                        window.isColumnDragging = false;
                    }, 100);

                    const itemEl = evt.item;
                    const columnId = itemEl.getAttribute('data-column-id');
                    const newOrder = evt.newIndex;

                    fetch(`/api/v1/columns/${columnId}/move`, {
                        method: 'PATCH',
                        headers: {
                            'Content-Type': 'application/json',
                        },
                        body: JSON.stringify({
                            new_order: newOrder
                        })
                    });
                }
            });
        }

        // 2. Cards Drag & Drop (Vertical / Cross-column)
        const lists = document.querySelectorAll('.cards-list');
        lists.forEach(list => {
            if (Sortable.get(list)) {
                Sortable.get(list).destroy();
            }
            new Sortable(list, {
                group: 'kanban-cards',
                animation: 150,
                ghostClass: 'opacity-40',
                dragClass: 'scale-105',
                onEnd: function (evt) {
                    const itemEl = evt.item;
                    const cardId = itemEl.getAttribute('data-card-id');
                    const targetColumnId = evt.to.getAttribute('data-column-id');
                    const newOrder = evt.newIndex;

                    fetch(`/api/v1/cards/${cardId}/move`, {
                        method: 'PATCH',
                        headers: {
                            'Content-Type': 'application/json',
                        },
                        body: JSON.stringify({
                            target_column_id: targetColumnId,
                            new_order: newOrder
                        })
                    });
                }
            });
        });
    }

    /**
     * Drag-to-Scroll Canvas Panning
     * Global document event delegation ensures panning works across HTMX swaps and board navigation.
     */
    let isCanvasDragging = false;
    let canvasStartX = 0, canvasStartY = 0;
    let canvasScrollLeft = 0, canvasScrollTop = 0;
    let activeCanvasContainer = null;
    let activeColumnList = null;
    let initialColScrollTop = 0;
    let hasCanvasDragged = false;

    document.addEventListener('mousedown', (e) => {
        if (e.button !== 0) return;

        const wrapper = document.getElementById('columns-container-wrapper');
        if (!wrapper || !wrapper.contains(e.target)) return;

        // Ignore interactive elements, cards, column headers, inputs, buttons, links, forms, modals
        if (e.target.closest('button, input, select, textarea, a, .card-item, .column-header, form, label, #modal-container')) {
            return;
        }

        const container = document.getElementById('columns-container');
        if (!container) return;

        isCanvasDragging = true;
        hasCanvasDragged = false;
        activeCanvasContainer = container;
        canvasStartX = e.clientX;
        canvasStartY = e.clientY;
        canvasScrollLeft = container.scrollLeft;
        canvasScrollTop = container.scrollTop;

        const colList = e.target.closest('.cards-list');
        if (colList) {
            activeColumnList = colList;
            initialColScrollTop = colList.scrollTop;
        } else {
            activeColumnList = null;
        }

        container.style.scrollSnapType = 'none';
        container.style.cursor = 'grabbing';
        document.body.style.userSelect = 'none';
    });

    document.addEventListener('mousemove', (e) => {
        if (!isCanvasDragging || !activeCanvasContainer) return;

        const dx = e.clientX - canvasStartX;
        const dy = e.clientY - canvasStartY;

        if (Math.abs(dx) > 3 || Math.abs(dy) > 3) {
            hasCanvasDragged = true;
        }

        activeCanvasContainer.scrollLeft = canvasScrollLeft - dx;

        if (activeColumnList) {
            activeColumnList.scrollTop = initialColScrollTop - dy;
        } else {
            activeContainer.scrollTop = canvasScrollTop - dy;
        }
    });

    const endCanvasDrag = () => {
        if (!isCanvasDragging) return;
        isCanvasDragging = false;
        if (activeCanvasContainer) {
            activeCanvasContainer.style.scrollSnapType = '';
            activeCanvasContainer.style.cursor = '';
        }
        document.body.style.userSelect = '';
        activeCanvasContainer = null;
        activeColumnList = null;
    };

    document.addEventListener('mouseup', endCanvasDrag);

    document.addEventListener('click', (e) => {
        if (hasCanvasDragged) {
            e.stopPropagation();
            e.preventDefault();
            hasCanvasDragged = false;
        }
    }, true);


    /**
     * Per-Board Scroll Preservation & Reset Manager
     */
    function getCurrentBoardId() {
        const container = document.getElementById('columns-container');
        if (container && container.getAttribute('data-board-id')) {
            return container.getAttribute('data-board-id');
        }
        const match = window.location.pathname.match(/\/board\/([a-f0-9]+)/i);
        return match ? match[1] : null;
    }

    function saveBoardScroll() {
        const boardId = getCurrentBoardId();
        const container = document.getElementById('columns-container');
        if (!boardId || !container) return;

        const scrollData = {
            left: container.scrollLeft,
            top: container.scrollTop,
            columns: {}
        };

        document.querySelectorAll('.cards-list').forEach(list => {
            const colItem = list.closest('.column-item');
            if (colItem) {
                const colId = colItem.getAttribute('data-column-id');
                if (colId) {
                    scrollData.columns[colId] = list.scrollTop;
                }
            }
        });

        sessionStorage.setItem(`trilho_board_scroll_${boardId}`, JSON.stringify(scrollData));
    }

    function restoreBoardScroll() {
        const boardId = getCurrentBoardId();
        const container = document.getElementById('columns-container');
        if (!boardId || !container) return;

        // Detect if user switched to a DIFFERENT board
        const lastBoard = sessionStorage.getItem('trilho_last_active_board_id');
        if (lastBoard && lastBoard !== boardId) {
            // Switched to a new board! Always open at top-left (0, 0)
            container.scrollLeft = 0;
            container.scrollTop = 0;
            sessionStorage.setItem('trilho_last_active_board_id', boardId);
            return;
        }
        sessionStorage.setItem('trilho_last_active_board_id', boardId);

        // Same board updates: restore saved scroll positions
        const savedRaw = sessionStorage.getItem(`trilho_board_scroll_${boardId}`);
        if (!savedRaw) return;

        try {
            const scrollData = JSON.parse(savedRaw);
            if (typeof scrollData.left === 'number') container.scrollLeft = scrollData.left;
            if (typeof scrollData.top === 'number') container.scrollTop = scrollData.top;

            if (scrollData.columns) {
                document.querySelectorAll('.cards-list').forEach(list => {
                    const colItem = list.closest('.column-item');
                    if (colItem) {
                        const colId = colItem.getAttribute('data-column-id');
                        if (colId && typeof scrollData.columns[colId] === 'number') {
                            list.scrollTop = scrollData.columns[colId];
                        }
                    }
                });
            }
        } catch (e) {
            console.error("Error restoring board scroll:", e);
        }
    }

    // Attach event listeners for scroll preservation & restoration
    window.addEventListener('beforeunload', saveBoardScroll);
    document.addEventListener('submit', saveBoardScroll);
    document.addEventListener('htmx:beforeRequest', saveBoardScroll);
    document.addEventListener('htmx:beforeSwap', saveBoardScroll);

    document.addEventListener("DOMContentLoaded", () => {
        initSortable();
        restoreBoardScroll();
    });

    document.addEventListener("htmx:afterSwap", () => {
        initSortable();
        restoreBoardScroll();
        requestAnimationFrame(restoreBoardScroll);
    });

    document.addEventListener("htmx:afterSettle", restoreBoardScroll);
})();
