/** @odoo-module **/

/**
 * Agrega tooltips nativos con el nombre completo de los cursos y filtros
 * al pasar el cursor sobre cualquier elemento de la barra lateral (Search Panel).
 */
document.addEventListener('mouseover', function (event) {
    var titleEl = event.target.closest('.o_search_panel_label_title, .o_search_panel_label');
    if (titleEl && !titleEl.getAttribute('title')) {
        var text = titleEl.textContent ? titleEl.textContent.trim() : '';
        if (text) {
            titleEl.setAttribute('title', text);
        }
    }
}, { passive: true });
