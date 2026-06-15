{
    'name': 'Avoirs Point de Vente',
    'version': '17.0.1.0.0',
    'category': 'Point of Sale',
    'summary': 'Suivi et gestion des avoirs clients POS',
    'description': """
        Module de suivi des avoirs clients
        ===================================
        
        Ce module permet de :
        * Suivre les avoirs et remboursements clients
        * Visualiser l'historique des avoirs par employé
        * Générer des rapports sur les avoirs
        * Filtrer et grouper les données par période
    """,
    'author': 'Votre Entreprise',
    'website': 'https://www.votreentreprise.com',
    'license': 'LGPL-3',
    'depends': [
        'point_of_sale',
    ],
    'data': [
        'security/ir.model.access.csv',
        'views/avoirs_pos_views.xml',
        'data/ir_cron.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}