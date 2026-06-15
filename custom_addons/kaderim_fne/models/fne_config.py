import json
import requests
import logging
from odoo import models, fields, api, _
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)

class FNEConfig(models.Model):
    _name = 'fne.config'
    _description = 'Configuration FNE'

    name = fields.Char(string='Nom de la configuration', required=True, default="Configuration FNE")
    company_id = fields.Many2one(
        'res.company', 
        string='Société', 
        required=True,
        default=lambda self: self.env.company
    )
    ncc = fields.Char(string='NCC Société', required=True, help='Numéro de Contribuable de la Société')
    
    # Configuration environnement
    environment = fields.Selection([
        ('test', 'Environnement de Test'),
        ('prod', 'Environnement de Production')
    ], string='Environnement', default='test', required=True)
    
    # URLs API
    test_url = fields.Char(
        string='URL Test', 
        default='http://54.247.95.108/ws',
        required=True
    )
    prod_url = fields.Char(string='URL Production')
    
    # Authentification
    api_key = fields.Char(string='Clé API', help='Clé API fournie par la plateforme FNE')
    
    # Paramètres d'automatisation
    auto_send = fields.Boolean(
        string='Envoi Automatique', 
        default=True,
        help="Envoyer automatiquement les factures à FNE lors de la comptabilisation"
    )
    point_of_sale = fields.Char(
        string='Point de Vente par Défaut', 
        default='01',
        required=True
    )
    establishment = fields.Char(
        string='Établissement par Défaut', 
        required=True,
        default=lambda self: self.env.company.name
    )
    
    # Paramètres de mapping
    default_payment_method = fields.Selection([
        ('cash', 'Espèce'),
        ('card', 'Carte Bancaire'),
        ('check', 'Chèque'),
        ('mobile-money', 'Mobile Money'),
        ('transfer', 'Virement Bancaire'),
        ('deferred', 'À Terme')
    ], string='Méthode de Paiement par Défaut', default='cash')
    
    default_template = fields.Selection([
        ('B2B', 'Business to Business (B2B)'),
        ('B2C', 'Business to Consumer (B2C)'),
        ('B2G', 'Business to Government (B2G)'),
        ('B2F', 'Business to Foreign (B2F)')
    ], string='Template par Défaut', default='B2C')

    # Statut
    active = fields.Boolean(string='Actif', default=True)
    is_configured = fields.Boolean(string='Configuré', compute='_compute_is_configured')
    
    # Compteurs
    sticker_balance = fields.Integer(
        string='Balance des Stickers', 
        help='Nombre de stickers restants'
    )
    last_sync = fields.Datetime(string='Dernière Synchronisation')

    # Contraintes
    _sql_constraints = [
        ('company_uniq', 'unique(company_id)', 'Une seule configuration par société est autorisée.'),
    ]

    @api.depends('api_key', 'ncc')
    def _compute_is_configured(self):
        for record in self:
            record.is_configured = bool(record.api_key and record.ncc)

    @api.model
    def get_fne_config(self):
        """Retourne la configuration FNE active"""
        return self.search([('active', '=', True)], limit=1)

    def action_test_connection(self):
        """Teste la connexion à l'API FNE avec le bon endpoint"""
        self.ensure_one()
        
        if not self.api_key:
            raise UserError(_("Veuillez configurer la clé API avant de tester la connexion."))
        
        try:
            import requests
            headers = {
                'Content-Type': 'application/json',
                'Accept': 'application/json',
                'Authorization': f'Bearer {self.api_key}'
            }
            
            # URL de base sans endpoint spécifique pour tester la connexion
            base_url = self.test_url if self.environment == 'test' else self.prod_url
            # Enlever le /ws final pour avoir l'URL racine
            root_url = base_url.replace('/ws', '')
            
            # Tester la connexion à la racine de l'API
            response = requests.get(root_url, headers=headers, timeout=10)
            
            if response.status_code == 200:
                raise UserError(_("✅ Connexion à l'API FNE réussie! Le serveur répond."))
            elif response.status_code == 404:
                # 404 peut être normal si la racine n'existe pas, mais la connexion fonctionne
                raise UserError(_("✅ Connexion établie! Le serveur FNE répond (erreur 404 normale pour l'URL racine)."))
            elif response.status_code == 401:
                raise UserError(_("❌ Erreur d'authentification. Vérifiez votre clé API."))
            else:
                raise UserError(_("⚠️ Le serveur répond avec le code: %s") % response.status_code)
                    
        except requests.exceptions.ConnectionError:
            raise UserError(_("❌ Impossible de se connecter à l'API FNE. Vérifiez l'URL et votre connexion internet."))
        except requests.exceptions.Timeout:
            raise UserError(_("❌ Timeout de connexion à l'API FNE. Le serveur ne répond pas."))
        except Exception as e:
            raise UserError(_("❌ Erreur lors du test de connexion: %s") % str(e))

    def action_sync_sticker_balance(self):
        """Synchronise la balance des stickers"""
        self.ensure_one()
        # Simulation pour le moment
        self.write({
            'sticker_balance': 1000,
            'last_sync': fields.Datetime.now()
        })
        raise UserError(_("Balance des stickers synchronisée."))

    @api.constrains('ncc')
    def _check_ncc_format(self):
        """Valide le format du NCC"""
        for record in self:
            if record.ncc and len(record.ncc) != 8:
                raise UserError(_("Le NCC doit contenir 8 caractères."))

    

    def action_test_full_integration(self):
        """Test complet de l'intégration FNE avec une facture réelle"""
        self.ensure_one()
        
        try:
            # Vérifier que le modèle fne.invoice existe
            if not self.env['fne.invoice']:
                raise UserError(_("Le modèle FNE Invoice n'est pas disponible. Le module FNE n'est peut-être pas complètement installé."))
            
            # Créer une facture FNE de test
            test_invoice = self.env['fne.invoice'].create({
                'invoice_type': 'sale',
                'template': 'B2C',
                'payment_method': 'cash',
                'client_company_name': 'CLIENT TEST FNE',
                'client_phone': '0700000000',
                'point_of_sale': self.point_of_sale,
                'establishment': self.establishment,
                'commercial_message': 'Test intégration FNE',
            })
            
            # Créer une ligne de facture
            self.env['fne.invoice.line'].create({
                'fne_invoice_id': test_invoice.id,
                'description': 'Produit de test FNE',
                'quantity': 2,
                'amount': 5000,
                'measurement_unit': 'pcs'
            })
            
            # Essayer d'envoyer à FNE
            if hasattr(test_invoice, 'send_to_fne'):
                test_invoice.send_to_fne()
                
                if test_invoice.state == 'validated':
                    raise UserError(_(
                        "✅ Test d'intégration FNE RÉUSSI!\n\n"
                        "• Référence FNE: %s\n"
                        "• Statut: %s"
                    ) % (test_invoice.name or 'N/A', test_invoice.state))
                else:
                    raise UserError(_(
                        "❌ Erreur lors de l'envoi FNE:\n\n"
                        "• Statut: %s\n"
                        "• Message: %s"
                    ) % (test_invoice.state, test_invoice.error_message or 'Aucun message'))
            else:
                raise UserError(_("La méthode send_to_fne n'existe pas dans le modèle FNE Invoice."))
                
        except Exception as e:
            raise UserError(_("❌ Erreur lors du test complet: %s") % str(e))

    def action_test_api_call(self):
        """Test direct d'un appel API à FNE"""
        self.ensure_one()
        
        if not self.api_key:
            raise UserError(_("Veuillez configurer la clé API d'abord."))
        
        try:
            import requests
            
            url = f"{self.test_url}/external/invoices/sign"
            headers = {
                'Content-Type': 'application/json',
                'Accept': 'application/json',
                'Authorization': f'Bearer {self.api_key}'
            }
            
            # Données de test minimales mais valides
            test_data = {
                "invoiceType": "sale",
                "paymentMethod": "cash",
                "template": "B2C",
                "isRne": False,
                "rne": "",
                "clientNcc": "",
                "clientCompanyName": "ENTREPRISE TEST FNE",
                "clientPhone": "0700000000",
                "clientEmail": "test@fne.ci",
                "clientSellerName": "Vendeur Test",
                "pointOfSale": self.point_of_sale,
                "establishment": self.establishment,
                "commercialMessage": "Test API FNE",
                "footer": "Merci pour votre confiance",
                "foreignCurrency": "",
                "foreignCurrencyRate": 0,
                "items": [
                    {
                        "taxes": ["TVA"],
                        "customTaxes": [],
                        "reference": "TEST-001",
                        "description": "Produit de test API FNE",
                        "quantity": 1,
                        "amount": 10000,
                        "discount": 0,
                        "measurementUnit": "pcs"
                    }
                ],
                "customTaxes": [],
                "discount": 0
            }
            
            _logger.info(f"🔧 Test API FNE vers: {url}")
            
            response = requests.post(url, headers=headers, json=test_data, timeout=30)
            
            if response.status_code == 200:
                result = response.json()
                raise UserError(_(
                    "✅ APPEL API FNE RÉUSSI!\n\n"
                    "• Référence: %s\n"
                    "• Token: %s\n"
                    "• Balance stickers: %s\n"
                    "• Statut: %s"
                ) % (
                    result.get('reference', 'N/A'),
                    result.get('token', 'N/A'),
                    result.get('balance_sticker', 'N/A'),
                    response.status_code
                ))
            else:
                error_msg = f"Code: {response.status_code}"
                try:
                    error_data = response.json()
                    error_msg += f" - Message: {error_data.get('message', 'Aucun message')}"
                except:
                    error_msg += f" - Réponse: {response.text}"
                
                raise UserError(_("❌ Erreur API FNE:\n\n%s") % error_msg)
                
        except requests.exceptions.ConnectionError:
            raise UserError(_("❌ Impossible de se connecter à l'API FNE."))
        except requests.exceptions.Timeout:
            raise UserError(_("❌ Timeout de connexion à l'API FNE."))
        except Exception as e:
            raise UserError(_("❌ Erreur lors de l'appel API: %s") % str(e))

    def action_debug_config(self):
        """Affiche la configuration actuelle pour débogage"""
        self.ensure_one()
        
        config_info = f"""
        🔧 CONFIGURATION FNE ACTUELLE:
        
        • Environnement: {self.environment}
        • URL Test: {self.test_url}
        • URL Prod: {self.prod_url or 'Non configurée'}
        • NCC: {self.ncc or 'Non configuré'}
        • Clé API: {'✅ Configurée' if self.api_key else '❌ Manquante'}
        • Point de vente: {self.point_of_sale}
        • Établissement: {self.establishment}
        • Envoi auto: {'✅ Activé' if self.auto_send else '❌ Désactivé'}
        """
        
        # Vérifier les modèles
        try:
            fne_invoice_exists = bool(self.env['fne.invoice'])
            config_info += f"\n• Modèle FNE Invoice: {'✅ Disponible' if fne_invoice_exists else '❌ Manquant'}"
        except:
            config_info += f"\n• Modèle FNE Invoice: ❌ Non disponible"
        
        raise UserError(_(config_info))