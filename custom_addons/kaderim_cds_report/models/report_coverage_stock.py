from odoo import models, fields


class ReportCoverageStock(models.Model):
    _name = 'report.coverage.stock'
    _description = 'Rapport de Couverture sur Période'
    _order = 'qte_a_commander desc'

    product_id = fields.Many2one(
        'product.product',
        string="Produit",
        readonly=True,
        ondelete='cascade'
    )
    default_code = fields.Char(
        related='product_id.default_code',
        string="Code Interne",
        readonly=True,
        store=True
    )
    qty_available = fields.Float(string="Stock Actuel", readonly=True)
    qty_wh = fields.Float(string="Stock WH/Stock", readonly=True)
    stock_reel = fields.Float(string="Stock Réel", readonly=True)
    total_vendu = fields.Float(string="Total Vendu (Période)", readonly=True)
    vmj = fields.Float(string="VMJ (Période)", readonly=True, digits=(16, 4))
    couverture_jours = fields.Float(string="Couverture (Jours)", readonly=True)
    couverture_cible = fields.Float(string="Couverture Cible (Jours)", readonly=True)
    qte_a_commander = fields.Float(string="Qté à Commander", readonly=True)