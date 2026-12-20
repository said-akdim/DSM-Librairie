{
    'name': 'DSM - Commandes Clients',
    'version': '18.0.1.0.0',
    'category': 'Sales',
    'summary': "Commandes clients librairie avec notification WhatsApp et "
               "réservation automatique à la réception",
    'description': """
Gestion des commandes clients de la librairie (hors fournitures scolaires)
============================================================================

Workflow :
1. Un client passe une ou plusieurs commandes (1 à N articles par commande).
2. À la validation d'une commande, le client reçoit un WhatsApp avec le
   numéro de commande et la liste des articles commandés.
3. À chaque réception de marchandises, le système vérifie si des articles
   reçus correspondent à des commandes clients en attente.
4. Si oui, une alerte s'affiche (avec le picking de réception) proposant de
   réserver les articles reçus pour les clients concernés.
5. Après réservation, chaque client est automatiquement averti par WhatsApp
   des articles reçus et réservés, avec la référence de retrait.

Configuration WhatsApp : Ventes → Configuration → Paramètres → DSM WhatsApp.
Trois modes : journalisation (défaut), Meta Cloud API, ou webhook générique.
    """,
    'author': 'DSM Librairie',
    'depends': ['sale_management', 'stock', 'mail', 'contacts', 'base_setup'],
    'data': [
        'security/ir.model.access.csv',
        'data/ir_sequence.xml',
        'wizard/reception_alert_wizard_views.xml',
        'views/customer_order_views.xml',
        'views/whatsapp_message_views.xml',
        'views/res_config_settings_views.xml',
        'views/menu.xml',
    ],
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
}
