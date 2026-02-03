# __manifest__.py
{
    "name": "Ems Leave Management",
    "version": "14.0.1.0.0",
    "depends": ["ems", "hr_holidays"],
    'author': "Deen Islam Robin",
    "data": [
        'security/ir.model.access.csv',
        "views/hr_leave.xml",
    ],
    "license": "LGPL-3",
}
