from odoo import models, fields, api, _
from odoo.exceptions import UserError
import logging

_logger = logging.getLogger(__name__)

class AccountMove(models.Model):
    _inherit = 'account.move'

    # Champs pour l'intégration FNE
    fne_reference = fields.Char(string='Référence FNE', readonly=True, copy=False)
    fne_token = fields.Char(string='Token FNE', readonly=True, copy=False)
    fne_qr_code_url = fields.Char(string='URL QR Code FNE', readonly=True, copy=False)
    fne_state = fields.Selection([
        ('draft', 'Brouillon FNE'),
        ('sent', 'Envoyée à FNE'),
        ('validated', 'Validée par FNE'),
        ('error', 'Erreur FNE')
    ], string='Statut FNE', readonly=True, default='draft')
    fne_invoice_id = fields.Many2one('fne.invoice', string='Facture FNE', readonly=True)

    def action_post(self):
        """Surcharge de la méthode de comptabilisation pour l'intégration FNE"""
        result = super().action_post()
        
        # Après la comptabilisation, créer la facture FNE pour les factures de vente
        if (self.move_type in ['out_invoice', 'out_refund'] and 
            self.invoice_date and self.invoice_date.year >= 2025):
            
            self._auto_create_fne_invoice()
        
        return result

    def _auto_create_fne_invoice(self):
        """Crée automatiquement une facture FNE pour cette facture"""
        try:
            # Vérifier si une FNE existe déjà
            if self.fne_invoice_id:
                return self.fne_invoice_id
            
            # Vérifier la configuration FNE
            config = self.env['fne.config'].get_fne_config()
            if not config or not config.auto_send:
                _logger.info(f"Envoi automatique FNE désactivé pour {self.name}")
                return False
            
            # Créer la facture FNE
            fne_invoice = self._create_fne_from_invoice()
            if fne_invoice and fne_invoice.auto_send:
                fne_invoice.send_to_fne()
                
            return fne_invoice
                
        except Exception as e:
            _logger.error(f"Erreur création automatique FNE pour {self.name}: {str(e)}")
            return False

    def _create_fne_from_invoice(self):
        """Crée une facture FNE à partir de cette facture Odoo"""
        FNEInvoice = self.env['fne.invoice']
        config = self.env['fne.config'].get_fne_config()
        
        if not config:
            return False

        # Déterminer le template
        template = 'B2B' if self.partner_id.vat else 'B2C'
        
        # Créer la facture FNE
        fne_invoice = FNEInvoice.create({
            'odoo_invoice_id': self.id,
            'invoice_type': 'sale',
            'template': template,
            'payment_method': config.default_payment_method,
            'client_company_name': self.partner_id.name or '',
            'client_ncc': self.partner_id.vat or '',
            'client_phone': self.partner_id.phone or self.partner_id.mobile or '00000000',
            'client_email': self.partner_id.email or '',
            'point_of_sale': config.point_of_sale,
            'establishment': config.establishment,
            'auto_send': True,
        })

        # Créer les lignes de facture
        self._create_fne_invoice_lines(fne_invoice)
        
        # Lier la facture FNE à la facture Odoo
        self.fne_invoice_id = fne_invoice.id
        
        return fne_invoice

    def _create_fne_invoice_lines(self, fne_invoice):
        """Crée les lignes FNE à partir des lignes de facture Odoo"""
        FNEInvoiceLine = self.env['fne.invoice.line']
        FNETax = self.env['fne.tax']
        
        for line in self.invoice_line_ids:
            # Ignorer les lignes sans produit
            if not line.product_id:
                continue
            
            # Taxe par défaut
            default_tax = FNETax.search([('code', '=', 'TVA')], limit=1)
            
            # Créer la ligne FNE
            FNEInvoiceLine.create({
                'fne_invoice_id': fne_invoice.id,
                'reference': line.product_id.default_code or '',
                'description': line.name or line.product_id.name,
                'quantity': line.quantity,
                'amount': line.price_unit,
                'discount': line.discount,
                'measurement_unit': line.product_uom_id.name or 'pcs',
                'tax_ids': [(6, 0, [default_tax.id])] if default_tax else [],
            })

    def action_view_fne_invoice(self):
        """Ouvre la facture FNE associée"""
        self.ensure_one()
        if not self.fne_invoice_id:
            raise UserError(_("Aucune facture FNE associée."))
        
        return {
            'type': 'ir.actions.act_window',
            'name': _('Facture FNE'),
            'res_model': 'fne.invoice',
            'res_id': self.fne_invoice_id.id,
            'view_mode': 'form',
            'target': 'current',
        }

    def action_send_to_fne_manual(self):
        """Envoie manuellement à FNE"""
        self.ensure_one()
        if not self.fne_invoice_id:
            self._auto_create_fne_invoice()
        
        if self.fne_invoice_id:
            return self.fne_invoice_id.action_send_to_fne()
        else:
            raise UserError(_("Impossible de créer la facture FNE."))

    @api.model
    def cron_sync_missing_fne(self):
        """Cron pour synchroniser les factures comptabilisées sans FNE"""
        missing_invoices = self.search([
            ('move_type', 'in', ['out_invoice', 'out_refund']),
            ('state', '=', 'posted'),
            ('fne_reference', '=', False),
            ('invoice_date', '>=', '2025-01-01'),
        ])
        
        synced_count = 0
        for invoice in missing_invoices:
            try:
                invoice._auto_create_fne_invoice()
                synced_count += 1
            except Exception as e:
                _logger.error(f"Erreur synchronisation FNE pour {invoice.name}: {str(e)}")
                continue
        
        _logger.info(f"Cron FNE: {synced_count} facture(s) synchronisée(s)")
        return synced_count