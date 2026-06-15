from random import choices
from odoo import models, fields

class SaleOrderPaymentWizard(models.TransientModel):
    _name = 'sale.order.payment.wizard'
    _description = 'Encaissement sur devis'

    sale_order_id = fields.Many2one(
        'sale.order',
        string='Devis',
        required=True
    )

    currency_id = fields.Many2one(
        'res.currency',
        related='sale_order_id.currency_id',
        store=True
    )

    amount = fields.Monetary(
        string='Montant à encaisser',
        required=True,
        currency_field='currency_id'
    )

    payment_method = fields.Selection(
        selection=[
            ('cash', 'Espèce'),
            ('wave', 'Wave'),
        ],
        default = 'cash'
    )

    def action_validate_payment(self):
        self.ensure_one()

        self.env['sale.order.payment'].create({
            'sale_order_id': self.sale_order_id.id,
            'amount': self.amount,
            'currency_id': self.currency_id.id,
        })

        return {'type': 'ir.actions.client', 'tag': 'reload'}