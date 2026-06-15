{
    'name': 'Intégration FNE - Facturation Normalisée Électronique',
    'version': '17.0.1.0.0',
    'category': 'Accounting',
    'summary': 'Intégration automatique avec la plateforme FNE de la DGI Côte d\'Ivoire',
    'description': """
        Module d'intégration automatique Odoo avec la plateforme de Facturation Normalisée Électronique (FNE)
        de la Direction Générale des Impôts de Côte d'Ivoire.
        
        Fonctionnalités:
        - Création automatique des factures FNE lors de la comptabilisation
        - Envoi automatique à la plateforme FNE
        - Gestion des erreurs et reprises automatiques
        - Conformité avec la loi de finances 2025
    """,
    'author': 'Votre Société',
    'website': 'https://www.votresociete.com',
    'depends': ['account', 'base', 'web'],
    'data': [
        'security/fne_security.xml',
        'security/ir.model.access.csv',
        
        'data/fne_tax_data.xml',
        'data/cron_data.xml',
        
        'views/fne_tax_views.xml',
        'views/fne_config_views.xml',
        'views/fne_invoice_views.xml',
        'views/account_move_views.xml',
        'views/menus.xml',
    ],
    'demo': [],
    'installable': True,
    'application': True,
    'auto_install': False,
    'license': 'LGPL-3',
}