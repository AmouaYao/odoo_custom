# -*- coding: utf-8 -*-
from typing_extensions import Required
from odoo import models, fields, api
import uuid
import base64 

class PosContainer(models.Model):
    _name = 'pos.container'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Panier pré-scanné par le rayonniste'
    _order = 'create_date desc'

    name = fields.Char(
        string='Code Panier', 
        required=True, copy=False, readonly=True, 
        default=lambda self: self._generate_container_code(),
        tracking=True
    )
    
    user_id = fields.Many2one(
        'res.users', string='Rayonniste', 
        default=lambda self: self.env.user, tracking=True
    )

    client_id = fields.Many2one(
        'res.partner',
        Required=True,
        tracking=True
    )

    client_phone = fields.Char(related='client_id.phone', string="Téléphone Client")
    client_email = fields.Char(related='client_id.email', string="Email Client")

    line_ids = fields.One2many(
        'pos.container.line', 'container_id', 
        string='Articles scannés'
    )

    company_id = fields.Many2one(
        'res.company', string='Société',
        default=lambda self: self.env.company, tracking=True
    )

    # Indispensable pour les champs Monetary (CFA)
    currency_id = fields.Many2one(
        'res.currency', related='company_id.currency_id', string="Devise"
    )

    # --- Champs financiers calculés ---
    amount_untaxed = fields.Monetary(
        string='Montant HT', compute='_compute_amounts', 
        currency_field='currency_id', store=True, tracking=True
    )
    amount_tax = fields.Monetary(
        string='TVA (18%)', compute='_compute_amounts', 
        currency_field='currency_id', store=True
    )
    amount_total = fields.Monetary(
        string='Total TTC', compute='_compute_amounts', 
        currency_field='currency_id', store=True, tracking=True
    )

    @api.depends('line_ids.total_amount')
    def _compute_amounts(self):
        for record in self:
            untaxed = sum(line.total_amount for line in record.line_ids)
            tax = untaxed * 0.18
            record.update({
                'amount_untaxed': untaxed,
                'amount_tax': tax,
                'amount_total': untaxed + tax,
            })

    state = fields.Selection([
        ('draft', 'En cours'),
        ('validated', 'Prêt pour Caisse'),
        ('scanned', 'Encaissé'),
        ('cancel', 'Annulé')
    ], default='draft', string='État', tracking=True)

    barcode_img = fields.Binary(string="Code-Barres 128", compute="_compute_barcode_img", store=True)

    def _generate_container_code(self):
        return 'C' + str(uuid.uuid4().int)[:7]

    @api.depends('name')
    def _compute_barcode_img(self):
        for record in self:
            if record.name:
                try:
                    # On génère le binaire brut
                    barcode_bin = self.env['ir.actions.report'].barcode(
                        'Code128', 
                        record.name, 
                        width=600, height=150, 
                        humanreadable=False
                    )
                    # On l'encode en Base64 pour Odoo
                    record.barcode_img = base64.b64encode(barcode_bin)
                except (ValueError, AttributeError):
                    record.barcode_img = False
            else:
                record.barcode_img = False


    def action_validate(self):
        self.write({'state': 'validated'})

    @api.model
    def get_container_products(self, barcode):
        container = self.search([('name', '=', barcode), ('state', '=', 'validated')], limit=1)
        if container:
            return {
                'id': container.id,
                'lines': [{'product_id': l.product_id.id, 'qty': l.qty} for l in container.line_ids]
            }
        return False    

class PosContainerLine(models.Model):
    _name = 'pos.container.line'
    _description = 'Ligne de produit'

    container_id = fields.Many2one('pos.container', ondelete='cascade')
    
    # company_id est nécessaire ici pour le domaine de product_id et les Record Rules
    company_id = fields.Many2one(related='container_id.company_id', store=True)
    currency_id = fields.Many2one(related='container_id.currency_id', string="Devise")
    
    product_id = fields.Many2one(
        'product.product', string='Produit', required=True,
        domain="[('available_in_pos', '=', True), '|', ('company_id', '=', False), ('company_id', '=', company_id)]"
    )
    
    qty = fields.Float(string='Quantité', default=1.0)
    
    udm = fields.Many2one(
        'uom.uom', string='UdM', 
        related='product_id.uom_id', readonly=True
    )
    
    price_unit = fields.Float(related='product_id.lst_price', string='Prix Unitaire', readonly=True)
    
    # Utilisation de Monetary pour le total de ligne
    total_amount = fields.Monetary(
        string='Total Ligne', compute='_compute_line_total', 
        currency_field='currency_id', store=True
    )

    @api.depends('qty', 'price_unit')
    def _compute_line_total(self):  
        for record in self:
            record.total_amount = record.qty * record.price_unit
