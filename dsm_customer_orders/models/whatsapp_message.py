import logging
import re

from odoo import models, fields, api, _

_logger = logging.getLogger(__name__)

try:
    import requests
except ImportError:  # pragma: no cover
    requests = None


class DsmWhatsappMessage(models.Model):
    """Journal des messages WhatsApp envoyés par le module.

    Le fournisseur d'envoi est configurable via les paramètres système :
      * ``dsm_whatsapp.provider`` : ``log`` (défaut), ``meta`` ou ``generic``
      * Meta Cloud API :
          - ``dsm_whatsapp.meta_phone_number_id``
          - ``dsm_whatsapp.meta_access_token``
          - ``dsm_whatsapp.meta_api_version`` (défaut ``v21.0``)
      * Webhook générique :
          - ``dsm_whatsapp.generic_url`` (POST JSON {phone, message})

    En mode ``log`` (défaut), le message est simplement journalisé et posté
    dans le chatter : le module fonctionne donc immédiatement sans
    configuration externe, et l'envoi réel peut être activé plus tard.
    """
    _name = 'dsm.whatsapp.message'
    _description = 'Message WhatsApp DSM'
    _order = 'create_date desc'
    _rec_name = 'partner_id'

    partner_id = fields.Many2one('res.partner', string='Destinataire', required=True)
    phone = fields.Char('Numéro', required=True)
    body = fields.Text('Message', required=True)
    order_id = fields.Many2one('dsm.customer.order', string='Commande', index=True)
    provider = fields.Char('Fournisseur', readonly=True)
    state = fields.Selection(
        [
            ('sent', 'Envoyé'),
            ('logged', 'Journalisé'),
            ('error', 'Erreur'),
        ],
        default='logged', string='État', readonly=True,
    )
    error_message = fields.Text('Détail erreur', readonly=True)

    # ── Normalisation du numéro ────────────────────────────────────────
    @api.model
    def _normalize_phone(self, raw):
        """Retourne le numéro au format international sans séparateurs."""
        if not raw:
            return False
        number = raw.strip()
        plus = number.startswith('+')
        digits = re.sub(r'\D', '', number)
        if not digits:
            return False
        # Numéro local marocain (0XXXXXXXXX) → +212XXXXXXXXX
        default_cc = self.env['ir.config_parameter'].sudo().get_param(
            'dsm_whatsapp.default_country_code', '212')
        if not plus and digits.startswith('0'):
            digits = default_cc + digits[1:]
        return digits

    # ── Point d'entrée public ──────────────────────────────────────────
    @api.model
    def send_message(self, partner, body, order=None):
        """Crée un enregistrement et tente l'envoi WhatsApp.

        Ne lève jamais d'exception : un échec d'envoi est journalisé pour ne
        pas bloquer le flux métier (confirmation de commande, réception…).
        """
        if not partner:
            return self.browse()
        raw = partner.mobile or partner.phone
        phone = self._normalize_phone(raw)
        icp = self.env['ir.config_parameter'].sudo()
        provider = icp.get_param('dsm_whatsapp.provider', 'log')

        msg = self.create({
            'partner_id': partner.id,
            'phone': phone or (raw or ''),
            'body': body,
            'order_id': order.id if order else False,
            'provider': provider,
        })

        if not phone:
            msg.write({
                'state': 'error',
                'error_message': _("Aucun numéro de téléphone valide pour ce client."),
            })
            msg._post_to_chatter(order, success=False)
            return msg

        try:
            if provider == 'meta':
                msg._send_meta(phone, body)
                msg.state = 'sent'
            elif provider == 'generic':
                msg._send_generic(phone, body)
                msg.state = 'sent'
            else:  # 'log'
                _logger.info("WhatsApp (log) → %s : %s", phone, body)
                msg.state = 'logged'
        except Exception as exc:  # noqa: BLE001 — on ne bloque pas le métier
            _logger.exception("Échec envoi WhatsApp vers %s", phone)
            msg.write({'state': 'error', 'error_message': str(exc)})

        msg._post_to_chatter(order, success=msg.state != 'error')
        return msg

    # ── Fournisseurs ───────────────────────────────────────────────────
    def _send_meta(self, phone, body):
        self.ensure_one()
        if requests is None:
            raise RuntimeError("La librairie Python 'requests' est indisponible.")
        icp = self.env['ir.config_parameter'].sudo()
        phone_number_id = icp.get_param('dsm_whatsapp.meta_phone_number_id')
        token = icp.get_param('dsm_whatsapp.meta_access_token')
        version = icp.get_param('dsm_whatsapp.meta_api_version', 'v21.0')
        if not phone_number_id or not token:
            raise RuntimeError(
                "Configuration Meta WhatsApp incomplète "
                "(phone_number_id / access_token).")
        url = f"https://graph.facebook.com/{version}/{phone_number_id}/messages"
        payload = {
            'messaging_product': 'whatsapp',
            'recipient_type': 'individual',
            'to': phone,
            'type': 'text',
            'text': {'preview_url': False, 'body': body},
        }
        resp = requests.post(
            url,
            headers={'Authorization': f'Bearer {token}',
                     'Content-Type': 'application/json'},
            json=payload, timeout=20,
        )
        if resp.status_code >= 300:
            raise RuntimeError(f"Meta API {resp.status_code}: {resp.text}")

    def _send_generic(self, phone, body):
        self.ensure_one()
        if requests is None:
            raise RuntimeError("La librairie Python 'requests' est indisponible.")
        icp = self.env['ir.config_parameter'].sudo()
        url = icp.get_param('dsm_whatsapp.generic_url')
        if not url:
            raise RuntimeError("URL du webhook WhatsApp générique non configurée.")
        resp = requests.post(
            url, json={'phone': phone, 'message': body}, timeout=20,
        )
        if resp.status_code >= 300:
            raise RuntimeError(f"Webhook {resp.status_code}: {resp.text}")

    # ── Chatter ────────────────────────────────────────────────────────
    def _post_to_chatter(self, order, success=True):
        self.ensure_one()
        icon = "✅" if success else "⚠️"
        note = _("%(icon)s WhatsApp (%(state)s) → %(phone)s<br/><pre>%(body)s</pre>") % {
            'icon': icon,
            'state': dict(self._fields['state'].selection).get(self.state, self.state),
            'phone': self.phone,
            'body': self.body,
        }
        if order:
            order.message_post(body=note)
        if self.partner_id:
            self.partner_id.message_post(body=note)
