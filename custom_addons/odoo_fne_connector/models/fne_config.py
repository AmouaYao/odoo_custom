from odoo import models, fields, api
from odoo.exceptions import ValidationError

class FNEConfiguration(models.Model):
    _name = 'fne.configuration'
    _description = 'Configuration FNE'
    _rec_name = 'name'

    # --- Informations principales ---
    name = fields.Char('Nom', required=True)
    api_url = fields.Char(
        'URL API FNE',
        required=True,
        default='http://54.247.95.108/ws',
        help="URL de l’API officielle du FNE fournie par la DGI."
    )
    api_key = fields.Char('Clé API', required=True, help="Identifiant public fourni par le FNE.")
    ncc = fields.Char('NCC (Numéro Compte Contribuable)', required=True)
    establishment = fields.Char('Établissement', required=True, help="Nom du point de vente ou magasin.")
    template = fields.Selection([
        ('B2B', 'Business to Business'),
        ('B2C', 'Business to Customer'),
    ], string='Template', default='B2B', help="Type de modèle de facture utilisé pour l’émission au FNE.")

    # --- État de la configuration ---
    active = fields.Boolean('Actif', default=True)

    # --- Liaisons avec les emplacements physiques ---
    location_ids = fields.Many2many(
        'stock.location',
        string='Emplacements liés',
        help="Liste des emplacements physiques utilisant cette configuration FNE."
    )

    # --- Contraintes ---
    @api.constrains('active')
    def _check_unique_active(self):
        """
        Empêche d’avoir plusieurs configurations FNE actives à la fois.
        """
        for record in self:
            if record.active and self.search_count([('active', '=', True), ('id', '!=', record.id)]) > 0:
                raise ValidationError("Une seule configuration FNE peut être active à la fois.")

    # --- Méthodes utilitaires ---
    @api.model
    def get_active_config(self, location_id=None):
        """
        Récupère la configuration FNE active.
        Si un emplacement (stock.location) est fourni, récupère celle liée à cet emplacement.
        """
        domain = [('active', '=', True)]
        if location_id:
            domain.append(('location_ids', 'in', [location_id]))
        return self.search(domain, limit=1)
