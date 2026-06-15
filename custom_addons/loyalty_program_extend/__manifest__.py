{
    'name': 'Extension du programme Remises & Fidélités',
    'version': '17.0.1.0.0',
    'category': 'Sales/Point of Sale',
    'summary': 'Sélection multi-sociétés pour les programmes de fidélité',
    'description': """
Extension du programme Remises & Fidélités.

Fonctionnalités :
- Sélection de plusieurs sociétés.
- Activation des programmes de fidélité par société.
- Gestion multi-sociétés Ajout de company_ids.
    """,
    'author': 'Amoua Yao',
    'website': 'https://votre-site.com',
    'license': 'LGPL-3',

    'depends': [
        'point_of_sale',
    ],

    'data': [
        'views/loyalty_program_views.xml',
    ],

    'installable': True,
    'application': False,
    'auto_install': False,
}