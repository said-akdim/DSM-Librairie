{
    'name': 'DSM - Commandes clients (institutionnel & comptoir)',
    'version': '18.0.1.0.0',
    'category': 'Sales/Sales',
    'summary': 'Clients institutionnels, commandes depuis listes scolaires, '
               'préparation des livraisons et suivi de statut',
    'description': """
Commandes clients DSM Librairie
===============================
S'appuie sur les modules natifs Ventes et Inventaire (livraison en 1 étape).

* Clients institutionnels : type de client (École, Entreprise, Administration),
  ICE, contact référent, liste de prix et conditions de paiement.
* Commande client enrichie : canal (Comptoir / Institutionnel), N° et date du
  bon de commande de l'établissement, date de livraison souhaitée.
* Statut de suivi calculé : Reçue, Confirmée, En préparation, Prête,
  Partiellement livrée, Livrée, Facturée, Annulée.
* Création d'une commande client depuis une liste scolaire adoptée.
* Préparation : file « À préparer », étapes En cours / Prête, livraisons
  partielles avec reliquat (natif), N° de BC sur le bon de livraison.
* Tableau de suivi kanban et champs lisibles par l'application mobile.
    """,
    'author': 'DSM Librairie',
    'depends': ['sale_management', 'sale_stock', 'account', 'dsm_school_supply_orders'],
    'data': [
        'security/ir.model.access.csv',
        'wizard/liste_commande_wizard_views.xml',
        'views/res_partner_views.xml',
        'views/sale_order_views.xml',
        'views/stock_picking_views.xml',
        'views/liste_scolaire_views.xml',
        'views/menu.xml',
        'report/report_deliveryslip.xml',
    ],
    'installable': True,
    'application': False,
    'license': 'LGPL-3',
}
