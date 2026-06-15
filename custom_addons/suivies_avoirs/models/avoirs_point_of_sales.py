# -*- coding: utf-8 -*-
from odoo import models, fields, api

class AvoirsPointOfSales(models.Model):
    _name = 'avoirs.points.of.sales'
    _description = 'Rapport des avoirs par POS'
    _order = 'date_order desc'

    order_line_id = fields.Many2one('pos.order.line', string="Ligne de commande")
    product_name = fields.Char(string="Produit")
    qty = fields.Float(string="Quantité")
    price_unit = fields.Float(string="Prix unitaire")
    price_subtotal_incl = fields.Float(string="Total TTC")
    
    caissier_id = fields.Many2one('res.users', string="Caissier")
    caissier = fields.Char(string="Nom du caissier")
    session_name = fields.Char(string="Session POS")
    caisse = fields.Char(string="Nom de la caisse")
    
    date_order = fields.Datetime(string="Date de la commande")
    pos_reference = fields.Char(string="Référence du ticket")
    state = fields.Selection([
        ('draft', 'Brouillon'),
        ('paid', 'Payé'),
        ('done', 'Terminé'),
        ('cancel', 'Annulé')
    ], string="État de la commande")

    company_id = fields.Many2one('res.company', string="Société")
    company_name = fields.Char(string="Magasin")

    @api.model
    def generate_daily_report(self):
        """Méthode pour récupérer les avoirs et les stocker dans le modèle"""
        self.env.cr.execute("""
            SELECT 
                l.id,
                l.full_product_name,
                l.qty,
                l.price_unit,
                l.price_subtotal_incl,
                o.user_id AS caissier_id,
                e.name AS caissier,
                s.name AS session_name,
                c.name AS caisse,
                o.date_order,
                o.pos_reference,
                o.state,
                o.company_id,
                rc.name AS company_name
            FROM pos_order_line l
            JOIN pos_order o ON l.order_id = o.id
            LEFT JOIN hr_employee e ON o.employee_id = e.id
            LEFT JOIN pos_session s ON o.session_id = s.id
            LEFT JOIN pos_config c ON s.config_id = c.id
            LEFT JOIN res_company rc ON o.company_id = rc.id
            WHERE l.qty < 0
              AND l.full_product_name IS NOT NULL
        """)
        rows = self.env.cr.fetchall()
        for row in rows:
            # Vérifie si l'avoir existe déjà pour éviter les doublons
            exists = self.search([('order_line_id', '=', row[0])])
            if not exists:
                self.create({
                    'order_line_id': row[0],
                    'product_name': row[1],
                    'qty': row[2],
                    'price_unit': row[3],
                    'price_subtotal_incl': row[4],
                    'caissier_id': row[5],
                    'caissier': row[6],
                    'session_name': row[7],
                    'caisse': row[8],
                    'date_order': row[9],
                    'pos_reference': row[10],
                    'state': row[11],
                    'company_id': row[12],
                    'company_name': row[13],
                })
