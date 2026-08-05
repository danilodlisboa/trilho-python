/**
 * Trilho Kanban Interactive Board Module
 * Manages Sortable.js drag-and-drop reordering (columns & cards) and drag-to-scroll canvas panning.
 */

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

// Drag-to-Scroll Canvas Panning (Click & Drag outside cards/headers/inputs to scroll canvas)
function initDragToScroll() {
    const wrapper = document.getElementById('columns-container-wrapper');
    if (!wrapper) return;

    let isDown = false;
    let startX, startY;
    let scrollLeft, scrollTop;
    let activeContainer = null;
    let activeColumnList = null;
    let initialColScrollTop = 0;
    let hasDragged = false;

    wrapper.addEventListener('mousedown', (e) => {
        if (e.button !== 0) return;

        // Ignore interactive elements, cards, column headers, inputs, buttons, links, forms, modals
        if (e.target.closest('button, input, select, textarea, a, .card-item, .column-header, form, label, #modal-container')) {
            return;
        }

        const container = document.getElementById('columns-container');
        if (!container) return;

        isDown = true;
        hasDragged = false;
        activeContainer = container;
        startX = e.clientX;
        startY = e.clientY;
        scrollLeft = container.scrollLeft;
        scrollTop = container.scrollTop;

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
        if (!isDown || !activeContainer) return;

        const dx = e.clientX - startX;
        const dy = e.clientY - startY;

        if (Math.abs(dx) > 3 || Math.abs(dy) > 3) {
            hasDragged = true;
        }

        activeContainer.scrollLeft = scrollLeft - dx;

        if (activeColumnList) {
            activeColumnList.scrollTop = initialColScrollTop - dy;
        } else {
            activeContainer.scrollTop = scrollTop - dy;
        }
    });

    const endDrag = () => {
        if (!isDown) return;
        isDown = false;
        if (activeContainer) {
            activeContainer.style.scrollSnapType = '';
            activeContainer.style.cursor = '';
        }
        document.body.style.userSelect = '';
        activeContainer = null;
        activeColumnList = null;
    };

    document.addEventListener('mouseup', endDrag);

    wrapper.addEventListener('click', (e) => {
        if (hasDragged) {
            e.stopPropagation();
            e.preventDefault();
            hasDragged = false;
        }
    }, true);
}

// Bind initialization handlers
document.addEventListener("DOMContentLoaded", () => {
    initSortable();
    initDragToScroll();
});

document.addEventListener("htmx:afterSwap", initSortable);
