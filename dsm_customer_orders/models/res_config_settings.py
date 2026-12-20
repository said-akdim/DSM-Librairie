from odoo import models, fields


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    dsm_whatsapp_provider = fields.Selection(
        [
            ('log', "Journalisation uniquement (aucun envoi)"),
            ('meta', "Meta WhatsApp Cloud API"),
            ('generic', "Webhook générique (POST JSON)"),
        ],
        string="Fournisseur WhatsApp", default='log',
        config_parameter='dsm_whatsapp.provider',
    )
    dsm_whatsapp_default_country_code = fields.Char(
        string="Indicatif pays par défaut", default='212',
        config_parameter='dsm_whatsapp.default_country_code',
        help="Indicatif ajouté aux numéros locaux commençant par 0 "
             "(212 = Maroc).",
    )
    dsm_whatsapp_meta_phone_number_id = fields.Char(
        string="Meta — Phone Number ID",
        config_parameter='dsm_whatsapp.meta_phone_number_id',
    )
    dsm_whatsapp_meta_access_token = fields.Char(
        string="Meta — Access Token",
        config_parameter='dsm_whatsapp.meta_access_token',
    )
    dsm_whatsapp_meta_api_version = fields.Char(
        string="Meta — Version API", default='v21.0',
        config_parameter='dsm_whatsapp.meta_api_version',
    )
    dsm_whatsapp_generic_url = fields.Char(
        string="Webhook — URL",
        config_parameter='dsm_whatsapp.generic_url',
    )
