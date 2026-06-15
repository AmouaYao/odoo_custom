{
    'name': 'Scan Rayonniste Rapide',
    'version': '17.0.1.0',
    'category': 'Sales/Point of Sale',
    'summary': 'Module de pré-scan pour fluidifier les caisses',
    'depends': ['base','product','point_of_sale', 'barcodes', 'mail','uom'],
    'data': [
        'security/ir.model.access.csv',
        'security/security.xml',
        'views/pos_container_views.xml',
        'reports/pos_container_report.xml',
        'reports/pos_container_templates.xml'
    ],
    'assets': {
        'point_of_sale._assets_pos': [
            'pos_caisse_flash/static/src/js/pos_container.js',
            'pos_caisse_flash/static/src/xml/ContainerButton.xml',
            'pos_caisse_flash/static/src/js/ContainerButton.js'
        ],
    },
    'installable': True,
    'application': True,
}
