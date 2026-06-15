from odoo import models, fields

class OdooExercice(models.Model):
    _name = "odoo_exercice"
    _description = "Entrainement par des exercices Odoo"


    name = fields.Char()

