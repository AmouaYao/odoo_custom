{
    'name': 'Encaissement sur devis de vente',
    'version': '17.0.1.0.0',
    'category': 'Sales',
    'summary': 'Suivi des encaissements sur devis de vente',
    'description': """
        Extension du module Vente.

        Fonctionnalités :
        - Gestion des encaissements sur devis
        - Suivi des montants reçus
        - Calcul du reste à encaisser
    """,
    'author': 'Amoua Yao',
    'license': 'LGPL-3',

    'depends': [
        'sale',
    ],

    'data': [
        'security/ir.model.access.csv',
        'views/sale_order_payment_wizard_form_views.xml',
         'views/sale_order_form_views.xml',
    ],

    'installable': True,
    'application': False,
    'auto_install': False,
}