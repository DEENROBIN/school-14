# -*- coding: utf-8 -*-
{
    'name': "Ems Bearer Card",

    'summary': """
        Ems Bearer Card Module""",
    'description': """
        Long description of module's purpose
    """,
    'author': "Deen Islam Robin",
    'website': "",
    'category': 'Uncategorized',
    'version': '0.1',
    'depends': ['base', 'ems'],
    # always loaded
    'data': [
        "security/ir.model.access.csv",
        "views/bearer_card.xml",
        "reports/bear_card_report.xml",

    ],
    "installable": True,
}
