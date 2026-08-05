/**
 * Trilho Custom Fields Modal Module
 * Handles dynamic select options container toggling and dynamic choice input additions.
 */

function toggleSelectOptions(val) {
    const sec = document.getElementById('select-options-section');
    if (!sec) return;
    if (val === 'select') {
        sec.classList.remove('hidden');
    } else {
        sec.classList.add('hidden');
    }
}

function addSelectOptionInput() {
    const list = document.getElementById('select-options-list');
    if (!list) return;

    const div = document.createElement('div');
    div.className = 'flex items-center gap-2';
    div.innerHTML = `
        <input type="text" name="options" placeholder="Another option choice" class="flex-1 px-3 py-1.5 bg-slate-900 border border-slate-700 rounded-lg text-xs text-slate-200 focus:outline-none focus:border-purple-500">
        <button type="button" onclick="this.parentElement.remove()" class="text-slate-500 hover:text-red-400 p-1">
            <i data-lucide="trash-2" class="w-3.5 h-3.5"></i>
        </button>
    `;
    list.appendChild(div);
    if (typeof lucide !== 'undefined') {
        lucide.createIcons();
    }
}
