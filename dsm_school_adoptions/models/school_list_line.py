from odoo import fields, models


class SchoolListLine(models.Model):
    _inherit = 'school.list.line'

    school_city = fields.Many2one(related='school_list_id.school_city', string='Ville')
    list_state = fields.Selection(
        related='school_list_id.state', string='État de la liste')
