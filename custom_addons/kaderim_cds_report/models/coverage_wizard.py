from odoo import models, fields, api
from odoo.exceptions import UserError


class CoverageReportWizard(models.TransientModel):
    _name = 'coverage.report.wizard'
    _description = 'Assistant de Rapport de Couverture'

    date_start = fields.Datetime(string="Date de Début", required=True, default=fields.Datetime.now)
    date_end = fields.Datetime(string="Date de Fin", required=True, default=fields.Datetime.now)
    couverture_cible = fields.Integer(string="Couverture Cible (Jours)", default=30, required=True)
    stock_reel = fields.Boolean(string="Stock Réel", default=False)
    marge_livraison = fields.Integer(string="Marge de Livraison (Jours)", default=1)

    @api.onchange('date_start', 'date_end')
    def _onchange_dates(self):
        if self.date_start and self.date_end:
            if self.date_start <= self.date_end:
                diff_temps = self.date_end - self.date_start
                self.couverture_cible = max(1, diff_temps.days + 1)
            else:
                self.couverture_cible = 1

    def action_generate_report(self):
        if self.date_start > self.date_end:
            raise UserError("La date de début doit être antérieure à la date de fin.")

        diff_temps = self.date_end - self.date_start
        nombre_jours = max(1, diff_temps.days + 1)

        # Nettoyage de la table temporaire avant insertion
        self.env.cr.execute("TRUNCATE TABLE report_coverage_stock")

        # Récupération des ventes POS sur la période
        pos_data = self.env['pos.order.line'].read_group(
            domain=[
                ('create_date', '>=', self.date_start),
                ('create_date', '<=', self.date_end),
                ('product_id', '!=', False),
                ('product_id.active', '=', True)
            ],
            fields=['product_id', 'qty'],
            groupby=['product_id']
        )
        
        sales_by_product = {}
        for item in pos_data:
            if item.get('product_id'):
                # read_group renvoie un tuple (id, 'Name') pour les champs Many2one
                pid = item['product_id'][0]
                sales_by_product[pid] = item['qty']

        # Utilisation de .sudo() pour lister tous les produits stockables sans restriction
        product_obj = self.env['product.product'].sudo().with_context(active_test=True)
        products = product_obj.search([('type', '=', 'product'), ('active', '=', True)])

        # Recherche de l'emplacement de l'entrepôt 'WH' en mode superutilisateur
        wh_warehouse = self.env['stock.warehouse'].sudo().search([('code', '=', 'WH')], limit=1)
        wh_location_id = wh_warehouse.lot_stock_id.id if wh_warehouse else False

        wh_stock_by_product = {}
        if wh_location_id:
            # .sudo() ici contourne les règles d'accès aux quants pour les utilisateurs restreints
            wh_quants = self.env['stock.quant'].sudo().read_group(
                domain=[('location_id', '=', wh_location_id), ('product_id.active', '=', True)],
                fields=['product_id', 'quantity'],
                groupby=['product_id']
            )

            for item in wh_quants:
                if item.get('product_id'):
                    pid = item['product_id'][0]
                    qty = item.get('quantity') or item.get('quantity:sum') or 0.0
                    wh_stock_by_product[pid] = qty

        lines_to_create = []
        for product in products:
            total_vendu = sales_by_product.get(product.id, 0.0)
            qty_wh = wh_stock_by_product.get(product.id, 0.0)

            is_wh = not self.stock_reel
            # .sudo() garantit d'obtenir la quantité globale réelle du produit
            qty_available = product.sudo().qty_available
            qty_stock_reel = qty_wh if is_wh else qty_available

            vmj = round(total_vendu / float(nombre_jours), 2)

            if vmj > 0:
                couverture_jours = int(qty_available / vmj)
            else:
                couverture_jours = 0

            qte_a_commander = 0.0
            if couverture_jours < self.couverture_cible:
                qte_a_commander = max(0, (vmj * (self.couverture_cible + self.marge_livraison)) - qty_available)

            lines_to_create.append({
                'product_id': product.id,
                'qty_available': qty_available,
                'qty_wh': qty_wh,
                'stock_reel': qty_stock_reel,
                'total_vendu': total_vendu,
                'vmj': vmj,
                'couverture_jours': couverture_jours,
                'couverture_cible': self.couverture_cible,
                'qte_a_commander': qte_a_commander,
            })

        if lines_to_create:
            self.env['report.coverage.stock'].create(lines_to_create)

        start_str = self.date_start.strftime('%d/%m/%Y %H:%M')
        end_str = self.date_end.strftime('%d/%m/%Y %H:%M')

        return {
            'name': f"Analyse du {start_str} au {end_str} ({nombre_jours} jours)",
            'type': 'ir.actions.act_window',
            'res_model': 'report.coverage.stock',
            'view_mode': 'tree',
            'target': 'current',
            'search_view_id': self.env.ref(
            'kaderim_cds_report.view_report_coverage_stock_search'
        ).id,   
        }
