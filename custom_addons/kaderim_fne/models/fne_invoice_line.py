from odoo import models, fields, api

class FNEInvoiceLine(models.Model):
    _name = 'fne.invoice.line'
    _description = 'Ligne de Facture FNE'

    fne_invoice_id = fields.Many2one('fne.invoice', string='Facture FNE', required=True, ondelete='cascade')
    sequence = fields.Integer(string='Sequence', default=10)
    
    # Informations article
    reference = fields.Char(string='Référence')
    description = fields.Char(string='Désignation', required=True)
    quantity = fields.Float(string='Quantité', required=True, default=1.0)
    amount = fields.Float(string='Prix Unitaire HT', required=True)
    discount = fields.Float(string='Remise (%)', default=0.0)
    measurement_unit = fields.Char(string='Unité de Mesure', default='pcs')
    
    # Taxes
    tax_ids = fields.Many2many('fne.tax', string='Taxes FNE')
    custom_tax_ids = fields.One2many('fne.custom.tax.line', 'fne_invoice_line_id', string='Taxes Personnalisées')

    def _prepare_line_data(self):
        """Prépare les données de ligne pour l'API FNE"""
        return {
            "taxes": [tax.code for tax in self.tax_ids],
            "customTaxes": [tax._prepare_tax_data() for tax in self.custom_tax_ids],
            "reference": self.reference or "",
            "description": self.description,
            "quantity": self.quantity,
            "amount": self.amount,
            "discount": self.discount,
            "measurementUnit": self.measurement_unit
        }