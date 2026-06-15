import requests
import json
import logging
from odoo import models, fields, api, _
from odoo.exceptions import UserError  

_logger = logging.getLogger(__name__)

class AccountMove(models.Model):
    _inherit = 'account.move'
    
    # Champs FNE
    fne_reference = fields.Char('Référence FNE', readonly=True, copy=False)
    fne_token = fields.Char('Token FNE', readonly=True, copy=False)
    fne_qr_code = fields.Char('QR Code FNE', readonly=True, copy=False)
    fne_sent = fields.Boolean('Envoyé à FNE', default=False, copy=False)
    fne_sent_date = fields.Datetime('Date envoi FNE', readonly=True, copy=False)
    fne_error = fields.Text('Erreur FNE', readonly=True, copy=False)
    fne_balance_sticker = fields.Integer('Balance Sticker', readonly=True)
    fne_warning = fields.Text('Avertissement FNE', readonly=True)
    
    def action_post(self):
        """Surcharge de la validation de facture pour envoyer à FNE"""
        res = super(AccountMove, self).action_post()
        
        # Envoyer à FNE seulement pour les factures clients
        for move in self:
            if move.move_type in ['out_invoice', 'out_refund'] and not move.fne_sent:
                try:
                    move.send_to_fne()
                except Exception as e:
                    _logger.error(f"Erreur lors de l'envoi à FNE: {str(e)}")
                    # Option: bloquer la validation ou juste logger
                    # raise UserError(f"Impossible d'envoyer à FNE: {str(e)}")
        
        return res
    
    def send_to_fne(self):
        """Envoie la facture à l'API FNE"""
        self.ensure_one()
        
        # Récupérer la configuration FNE
        config = self.env['fne.configuration'].get_active_config()
        if not config:
            raise UserError(_("Aucune configuration FNE active trouvée."))
        
        # Préparer les données de la facture
        payload = self._prepare_fne_payload(config)
        
        # Appel API
        headers = {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {config.api_key}',
            'X-API-Secret': config.api_secret
        }
        
        try:
            response = requests.post(
                f"{config.api_url}/invoices",
                headers=headers,
                json=payload,
                timeout=30
            )
            
            if response.status_code == 200:
                data = response.json()
                
                # Mise à jour des champs FNE
                self.write({
                    'fne_sent': True,
                    'fne_sent_date': fields.Datetime.now(),
                    'fne_reference': data.get('reference'),
                    'fne_token': data.get('token'),
                    'fne_qr_code': data.get('token'),  # Le token sert pour le QR code
                    'fne_balance_sticker': data.get('balance_sticker'),
                    'fne_warning': data.get('warning'),
                    'fne_error': False
                })
                
                _logger.info(f"Facture {self.name} envoyée à FNE avec succès. Référence: {data.get('reference')}")
                
            else:
                error_msg = f"Erreur {response.status_code}: {response.text}"
                self.write({
                    'fne_error': error_msg,
                    'fne_sent': False
                })
                raise UserError(_(f"Erreur lors de l'envoi à FNE:\n{error_msg}"))
                
        except requests.exceptions.RequestException as e:
            error_msg = f"Erreur de connexion: {str(e)}"
            self.write({
                'fne_error': error_msg,
                'fne_sent': False
            })
            raise UserError(_(error_msg))
    
    def _prepare_fne_payload(self, config):
        """Prépare le payload JSON pour l'API FNE"""
        self.ensure_one()
        
        # Déterminer le type de facture
        invoice_type = 'sale' if self.move_type == 'out_invoice' else 'refund'
        
        # Préparer les lignes de facture
        items = []
        for line in self.invoice_line_ids.filtered(lambda l: not l.display_type):
            
            # Déterminer les taxes
            tax_names = line.tax_ids.mapped('name')
            custom_taxes = []
            
            # Exemple: extraction des taxes personnalisées
            # À adapter selon votre configuration de taxes Odoo
            for tax in line.tax_ids:
                if 'GRA' in tax.name or 'AIRSI' in tax.name:
                    custom_taxes.append({
                        'name': tax.name,
                        'amount': tax.amount
                    })
            
            item = {
                'reference': line.product_id.default_code or f'PROD-{line.product_id.id}',
                'description': line.name,
                'quantity': line.quantity,
                'amount': line.price_unit,
                'discount': line.discount,
                'measurementUnit': line.product_uom_id.name or 'pcs',
                'taxes': tax_names or ['TVA'],
                'customTaxes': custom_taxes
            }
            items.append(item)
        
        # Méthode de paiement
        payment_method = 'cash'  # Par défaut
        # Vous pouvez mapper selon vos conditions de paiement
        if self.invoice_payment_term_id:
            if 'mobile' in self.invoice_payment_term_id.name.lower():
                payment_method = 'mobile-money'
            elif 'carte' in self.invoice_payment_term_id.name.lower():
                payment_method = 'card'
        
        # Construction du payload
        payload = {
            'invoiceType': invoice_type,
            'paymentMethod': payment_method,
            'template': config.template,
            'clientNcc': self.partner_id.vat or '',  # NCC du client
            'clientCompanyName': self.partner_id.name,
            'clientPhone': self.partner_id.phone or self.partner_id.mobile or '',
            'clientEmail': self.partner_id.email or '',
            'clientSellerName': self.user_id.name,  # Commercial
            'pointOfSale': config.point_of_sale,
            'establishment': config.establishment,
            'commercialMessage': self.narration or 'Merci pour votre confiance',
            'footer': self.company_id.name,
            'foreignCurrency': self.currency_id.name if self.currency_id != self.company_id.currency_id else '',
            'foreignCurrencyRate': str(self.currency_id.rate) if self.currency_id != self.company_id.currency_id else '',
            'items': items,
            'customTaxes': [], 
            'discount': 0  
        }
        
        return payload
    
    def action_retry_fne(self):
        """Action pour renvoyer manuellement à FNE"""
        for move in self:
            if move.state == 'posted':
                move.send_to_fne()