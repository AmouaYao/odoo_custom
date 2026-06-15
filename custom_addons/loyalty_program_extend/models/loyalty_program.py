from odoo import models, fields, api

class LoyaltyProgram(models.Model):
    _inherit = 'loyalty.program'

    company_ids = fields.Many2many(
        'res.company',
        string="Sociétés concernées"
    )

    def _is_company_allowed(self):
        self.ensure_one()
        return not self.company_ids or self.env.company in self.company_ids


    def _get_valid_loyalty_programs(self):
        programs = super()._get_valid_loyalty_programs()

        return programs.filtered(
        lambda p: not p.company_ids or self.env.company in p.company_ids
    )

    def _get_pos_ui_loyalty_programs(self):
        programs = super()._get_pos_ui_loyalty_programs()

        return programs.filtered(
        lambda p: not p.company_ids or self.env.company in p.company_ids
    )

    @api.model
    def create(self, vals):
        if not vals.get('company_ids'):
            vals['company_ids'] = [(6, 0, self.env['res.company'].search([]).ids)]
        return super().create(vals)