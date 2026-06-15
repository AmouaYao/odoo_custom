from odoo import models, fields, api

class FNETax(models.Model):
    _name = 'fne.tax'
    _description = 'Taxes FNE'
    _order = 'code'

    name = fields.Char(string='Nom', required=True)
    code = fields.Selection([
        ('TVA', 'TVA normal - 18%'),
        ('TVAB', 'TVA réduit - 9%'),
        ('TVAC', 'TVA exo conv - 0%'),
        ('TVAD', 'TVA exo leg - 0%'),
    ], string='Code Taxe', required=True)
    amount = fields.Float(string='Taux (%)', required=True)
    active = fields.Boolean(string='Actif', default=True)
    description = fields.Text(string='Description')

    _sql_constraints = [
        ('code_uniq', 'unique(code)', 'Le code taxe doit être unique.'),
    ]

    @api.model
    def get_tax_by_code(self, code):
        """Retourne la taxe par son code"""
        return self.search([('code', '=', code), ('active', '=', True)], limit=1)

class FNECustomTax(models.Model):
    _name = 'fne.custom.tax'
    _description = 'Taxes Personnalisées FNE'

    fne_invoice_id = fields.Many2one('fne.invoice', string='Facture FNE')
    name = fields.Char(string='Nom', required=True)
    amount = fields.Float(string='Taux (%)', required=True)

    def _prepare_tax_data(self):
        return {
            "name": self.name,
            "amount": self.amount
        }

class FNECustomTaxLine(models.Model):
    _name = 'fne.custom.tax.line'
    _description = 'Taxes Personnalisées par Ligne FNE'

    fne_invoice_line_id = fields.Many2one('fne.invoice.line', string='Ligne Facture FNE')
    name = fields.Char(string='Nom', required=True)
    amount = fields.Float(string='Taux (%)', required=True)

    def _prepare_tax_data(self):
        return {
            "name": self.name,
            "amount": self.amount
        }