{
    'name': 'Odoo FNE Connector',
    'version': '1.0',
    'category': 'Accounting',
    'summary': 'Connecteur pour la Facture Normalisée Électronique (Côte d\'Ivoire)',
    'description': """
        Ce module permet d'envoyer automatiquement les factures Odoo 
        vers la plateforme FNE de la DGI ivoirienne.
    """,
    'author':'Amoua Yao',
    'depends': ['account', 'sale'],
    'data': [
        'security/fne_security.xml',
        'views/fne_config_views.xml',
        'views/account_move_views.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}