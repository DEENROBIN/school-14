odoo.define('ems_student_portal.sidebar_toggle', function (require) {
    "use strict";

    // DOM is already ready in Odoo frontend
    const toggle = document.getElementById('sp-toggle');
    const sidebar = document.getElementById('sp-sidebar');
    const backdrop = document.getElementById('sp-backdrop');

    if (!toggle || !sidebar || !backdrop) {
        return;
    }

    toggle.addEventListener('click', function () {
        sidebar.classList.add('show');
        backdrop.classList.add('show');
    });

    backdrop.addEventListener('click', function () {
        sidebar.classList.remove('show');
        backdrop.classList.remove('show');
    });
});
