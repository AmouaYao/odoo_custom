import json
import requests
import logging
from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError

_logger = logging.getLogger(__name__)

class FNEInvoice(models.Model):
    _name = 'fne.invoice'
    _description = 'Facture FNE'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'create_date desc'

    # Champs de base
    name = fields.Char(string='Référence FNE', readonly=True, copy=False)
    odoo_invoice_id = fields.Many2one('account.move', string='Facture Odoo', domain=[('move_type', 'in', ['out_invoice', 'out_refund'])])
    invoice_type = fields.Selection([
        ('sale', 'Facture de Vente'),
        ('purchase', 'Bordereau d\'Achat')
    ], string='Type de Facture', required=True, default='sale')
    
    # Template et paiement
    template = fields.Selection([
        ('B2B', 'Business to Business (B2B)'),
        ('B2C', 'Business to Consumer (B2C)'),
        ('B2G', 'Business to Government (B2G)'),
        ('B2F', 'Business to Foreign (B2F)')
    ], string='Template', required=True, default='B2B')
    
    payment_method = fields.Selection([
        ('cash', 'Espèce'),
        ('card', 'Carte Bancaire'),
        ('check', 'Chèque'),
        ('mobile-money', 'Mobile Money'),
        ('transfer', 'Virement Bancaire'),
        ('deferred', 'À Terme')
    ], string='Méthode de Paiement', required=True, default='cash')
    
    # Informations client
    client_ncc = fields.Char(string='NCC Client')
    client_company_name = fields.Char(string='Nom du Client', required=True)
    client_phone = fields.Char(string='Téléphone Client', required=True)
    client_email = fields.Char(string='Email Client')
    client_seller_name = fields.Char(string='Nom du Vendeur')
    
    # Informations établissement
    point_of_sale = fields.Char(string='Point de Vente', required=True, default='01')
    establishment = fields.Char(string='Établissement', required=True)
    
    # Messages
    commercial_message = fields.Char(string='Message Commercial')
    footer = fields.Char(string='Message Personnel')
    
    # Devise étrangère
    foreign_currency = fields.Selection([
        ('XOF', 'XOF - Franc CFA'),
        ('USD', 'USD - Dollar Américain'),
        ('EUR', 'EUR - Euro'),
        ('JPY', 'JPY - Yen Japonais'),
    ], string='Devise Étrangère')
    foreign_currency_rate = fields.Float(string='Taux de Change', default=0.0)
    
    # Relation avec reçu
    is_rne = fields.Boolean(string='Relié à un RNE')
    rne = fields.Char(string='Numéro RNE')
    
    # Items et taxes
    fne_invoice_line_ids = fields.One2many('fne.invoice.line', 'fne_invoice_id', string='Lignes')
    custom_tax_ids = fields.One2many('fne.custom.tax', 'fne_invoice_id', string='Taxes Personnalisées')
    discount = fields.Float(string='Remise sur Total HT (%)', default=0.0)
    
    # Statut et suivi
    state = fields.Selection([
        ('draft', 'Brouillon'),
        ('sent', 'Envoyée à FNE'),
        ('validated', 'Validée par FNE'),
        ('error', 'Erreur'),
        ('canceled', 'Annulée')
    ], string='Statut', default='draft', tracking=True)
    
    # Réponse FNE
    token = fields.Char(string='Token FNE', readonly=True)
    qr_code_url = fields.Char(string='URL QR Code', compute='_compute_qr_code_url')
    response_data = fields.Text(string='Réponse FNE Complète', readonly=True)
    error_message = fields.Char(string='Message d\'Erreur')
    
    # Métadonnées
    fne_invoice_id = fields.Char(string='ID FNE', readonly=True)
    send_date = fields.Datetime(string='Date d\'Envoi', readonly=True)
    validation_date = fields.Datetime(string='Date de Validation', readonly=True)
    
    # Automatisation
    auto_send = fields.Boolean(string='Envoi Automatique', default=True)

    @api.depends('token')
    def _compute_qr_code_url(self):
        for record in self:
            record.qr_code_url = record.token if record.token else False

    # Contraintes
    @api.constrains('client_ncc')
    def _check_client_ncc_b2b(self):
        for record in self:
            if record.template == 'B2B' and not record.client_ncc:
                raise ValidationError(_("Le NCC client est obligatoire pour les factures B2B."))

    # Méthodes d'action
    def action_send_to_fne(self):
        """Envoie la facture à la plateforme FNE"""
        for record in self:
          
            if not record.fne_invoice_line_ids:
                raise UserError(_("Veuillez ajouter au moins une ligne à la facture."))
            
            record.send_to_fne()
        return True

    def send_to_fne(self):
        """Méthode principale d'envoi à FNE"""
        self.ensure_one()
        
        try:
            config = self.env['fne.config'].get_fne_config()
            if not config:
                raise UserError(_("Configuration FNE non trouvée."))
            
            url = f"{config.test_url if config.environment == 'test' else config.prod_url}/external/invoices/sign"
            headers = self._get_headers()
            data = self._prepare_invoice_data()
            
            _logger.info(f"Envoi facture FNE à {url}")
            response = requests.post(url, headers=headers, json=data, timeout=30)
            
            if response.status_code == 200:
                self._process_success_response(response.json())
            else:
                self._process_error_response(response)
                
        except requests.exceptions.RequestException as e:
            self._handle_request_exception(e)
        except Exception as e:
            _logger.error(f"Erreur inattendue: {str(e)}")
            self._handle_unexpected_error(e)

    def _get_headers(self):
        """Retourne les headers pour l'API FNE"""
        config = self.env['fne.config'].get_fne_config()
        if not config or not config.api_key:
            raise UserError(_("Clé API FNE non configurée."))
        
        return {
            'Content-Type': 'application/json',
            'Accept': 'application/json',
            'Authorization': f'Bearer {config.api_key}'
        }

    def _prepare_invoice_data(self):
        """Prépare les données pour l'API FNE"""
        return {
            "invoiceType": self.invoice_type,
            "paymentMethod": self.payment_method,
            "template": self.template,
            "isRne": self.is_rne,
            "rne": self.rne if self.is_rne else "",
            "clientNcc": self.client_ncc or "",
            "clientCompanyName": self.client_company_name,
            "clientPhone": self.client_phone,
            "clientEmail": self.client_email or "",
            "clientSellerName": self.client_seller_name or "",
            "pointOfSale": self.point_of_sale,
            "establishment": self.establishment,
            "commercialMessage": self.commercial_message or "",
            "footer": self.footer or "",
            "foreignCurrency": self.foreign_currency or "",
            "foreignCurrencyRate": self.foreign_currency_rate or 0,
            "items": [line._prepare_line_data() for line in self.fne_invoice_line_ids],
            "customTaxes": [tax._prepare_tax_data() for tax in self.custom_tax_ids],
            "discount": self.discount
        }

    def _process_success_response(self, response_data):
        """Traite la réponse réussie de l'API FNE"""
        self.write({
            'name': response_data.get('reference'),
            'token': response_data.get('token'),
            'fne_invoice_id': response_data.get('invoice', {}).get('id'),
            'state': 'validated',
            'response_data': json.dumps(response_data, indent=2, ensure_ascii=False),
            'error_message': False,
            'send_date': fields.Datetime.now(),
            'validation_date': fields.Datetime.now()
        })
        
        # Mettre à jour la facture Odoo si elle existe
        if self.odoo_invoice_id:
            self.odoo_invoice_id.write({
                'fne_reference': response_data.get('reference'),
                'fne_token': response_data.get('token'),
                'fne_qr_code_url': response_data.get('token'),
                'fne_state': 'validated'
            })

    def _process_error_response(self, response):
        """Traite les erreurs de l'API FNE"""
        try:
            error_data = response.json()
            error_msg = error_data.get('message', 'Erreur inconnue')
        except:
            error_msg = f"Erreur HTTP {response.status_code}"
        
        self.write({
            'state': 'error',
            'error_message': error_msg,
            'send_date': fields.Datetime.now()
        })
        
        _logger.error(f"Erreur FNE: {error_msg}")
        raise UserError(_("Erreur FNE: %s") % error_msg)

    def _handle_request_exception(self, exception):
        """Gère les exceptions de requête"""
        error_msg = str(exception)
        self.write({
            'state': 'error',
            'error_message': error_msg,
            'send_date': fields.Datetime.now()
        })
        raise UserError(_("Erreur de connexion FNE: %s") % error_msg)

    def _handle_unexpected_error(self, exception):
        """Gère les erreurs inattendues"""
        error_msg = str(exception)
        self.write({
            'state': 'error',
            'error_message': error_msg,
            'send_date': fields.Datetime.now()
        })
        raise UserError(_("Erreur inattendue: %s") % error_msg)

    def action_view_qr_code(self):
        """Ouvre l'URL du QR Code"""
        self.ensure_one()
        if not self.qr_code_url:
            raise UserError(_("Aucun QR Code disponible."))
        
        return {
            'type': 'ir.actions.act_url',
            'url': self.qr_code_url,
            'target': 'new',
        }

    def action_reset_to_draft(self):
        """Réinitialise la facture à l'état brouillon"""
        self.ensure_one()
        if self.state not in ['error', 'canceled']:
            raise UserError(_("Seules les factures en erreur ou annulées peuvent être réinitialisées."))
        
        self.write({
            'state': 'draft',
            'error_message': False,
            'send_date': False,
            'validation_date': False
        })

    @api.model
    def create(self, vals):
        """Surcharge de la création pour générer un nom temporaire"""
        if not vals.get('name'):
            vals['name'] = self.env['ir.sequence'].next_by_code('fne.invoice.temp') or 'Nouvelle'
        return super().create(vals)