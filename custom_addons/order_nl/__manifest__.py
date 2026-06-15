{
    'name': 'Commandes non livrées',
    'version': '1.0',
    'category': 'Sales',
    'summary': 'Suivis des Produits commandés non livrés',
    'description': """
        Module pour suivre les livraisons des produits commandés par les magasins
        dont certains ou aucun n'as été livré.
    """,
    'author': 'Amoua Yao',
    'depends': ['sale', ],
    'external_dependencies': {
    },
    'data': [ 
        'views/sale_not_delivered_views.xml',
    ],
    
    'installable': True,
    'application': False,
    'license': 'LGPL-3',
}