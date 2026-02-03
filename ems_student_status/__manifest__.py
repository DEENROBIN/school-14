# -*- coding: utf-8 -*-
{
    # =====[ name ]=====
    'name': "EMS Student Status",
    # =====[ author ]=====
    'author': "Deen Islam Robin",
    # =====[ website ]=====
    'website': "",
    # =====[ category ]=====
    'category': 'Uncategorized',
    # =====[ version ]=====
    'version': '0.1',
    # =====[ depends ]=====
    'depends': ['openeducat_core', 'ems', 'account'],
    # =====[ data ]=====
    'data': [
        # =====[ security ]=====
        # 'security/ir.model.access.csv',
        # =====[ report & menus ]=====

        # # =====[ views ]=====
        'data/sequence.xml',
        'views/student_status.xml'
        # 'views/all_additional_exam.xml',
    ],
    # =====[ end ]=====
}
