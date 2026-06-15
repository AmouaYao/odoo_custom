from odoo import models, fields, api

class StockMove(models.Model):
    _inherit = 'stock.move'
    
    is_not_fully_delivered = fields.Boolean(
        string="Non livré",
        compute='_compute_is_not_fully_delivered',
        store=True
    )
    
    qty_remaining = fields.Float(
        string="Quantité restante",
        compute='_compute_is_not_fully_delivered',
        store=True
    )
    
    @api.depends('product_uom_qty', 'quantity', 'state')
    def _compute_is_not_fully_delivered(self):
        for move in self:
            if move.state in ['done', 'cancel']:
                move.is_not_fully_delivered = False
                move.qty_remaining = 0
            else:
                move.qty_remaining = move.product_uom_qty - move.quantity
                move.is_not_fully_delivered = move.quantity < move.product_uom_qty