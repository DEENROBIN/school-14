# -*- coding: utf-8 -*-

{
    "name": "Ems Waiver",
    # ------------------------------
    "version": "14.0.1",
    # ------------------------------
    "author": "Deen Islam",
    # ------------------------------
    "depends": ["base", "openeducat_core", "openeducat_fees", "ems"],
    # ------------------------------
    "data": [
        # ------------------------------
        'views/waiver_configure.xml',
        'views/admission_waiver.xml',
        'views/fees_head_configure.xml',

        # 'reports/report_view.xml',
        'security/ir.model.access.csv',
        'menus/waiver_menus.xml',
        # ------------------------------
    ],
}
