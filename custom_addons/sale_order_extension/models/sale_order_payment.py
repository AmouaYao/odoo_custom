from odoo import models, fields, api

class SaleOrderPayment(models.Model):
    _name = 'sale.order.payment'
    _description = 'Encaissement sur devis'
    _rec_name = 'sale_order_id'
    _order = 'payment_date desc'

    sale_order_id = fields.Many2one(
        'sale.order',
        string='Devis',
        required=True,
        ondelete='cascade'
    )

    currency_id = fields.Many2one(
        'res.currency',
        related='sale_order_id.currency_id',
        store=True
    )

    amount = fields.Monetary(
        string='Montant encaissé',
        required=True,
        currency_field='currency_id'
    )

    payment_method = fields.Selection(
        selection=[
            ('cash', 'Espèce'),
            ('wave', 'Wave'),
        ],
        string='Mode d\'encaissement',
        default='cash'
    )

    payment_date = fields.Date(
        string='Date d\'encaissement',
        default=fields.Date.today,
        required=True
    )


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    payment_ids = fields.One2many(
        'sale.order.payment',
        'sale_order_id',
        string='Encaissements'
    )

    total_paid = fields.Monetary(
        string='Total encaissé',
        compute='_compute_total_paid',
        currency_field='currency_id',
        store=True,
    )

    balance_due = fields.Monetary(
        string='Reste à payer',
        compute='_compute_balance_due',
        currency_field='currency_id',
        store=True,
    )

    is_sold = fields.Selection(
        selection=[
            ('partial_sold', 'Partiellement soldé'),
            ('complete_sold', 'Soldé'),
            ('no_sold', 'Non soldé'),
        ],
        string='État de solde',
        default='no_sold',
        compute='_compute_is_sold',
        store=True,
    )

    @api.depends('total_paid', 'amount_total')
    def _compute_is_sold(self):
        for order in self:
            if order.total_paid <= 0:
                order.is_sold = 'no_sold'
            elif order.total_paid >= order.amount_total:
                order.is_sold = 'complete_sold'
            else:
                order.is_sold = 'partial_sold'

    @api.depends('payment_ids.amount')
    def _compute_total_paid(self):
        for order in self:
            order.total_paid = sum(order.payment_ids.mapped('amount'))

    @api.depends('amount_total', 'total_paid')
    def _compute_balance_due(self):
        for order in self:
            order.balance_due = order.amount_total - order.total_paid

    def action_open_payment_wizard(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Encaissement sur devis',
            'res_model': 'sale.order.payment.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_sale_order_id': self.id,
                'default_amount': self.amount_total,
            },
        }