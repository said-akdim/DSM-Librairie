{
    'name': 'DSM - Onglets de la fiche livre',
    'version': '18.0.1.0.0',
    'category': 'Inventory',
    'summary': "Présente les onglets fournisseurs, commandes et réservations sous forme de tableaux",
    'description': """
Remplace les textes des onglets de dsm_book_supplier par des tableaux :

* Disponibilité : un distributeur par ligne, avec état, stock, prix et délai
* Commandes en cours : une ligne par bon de commande, avec le reste à recevoir
* Réservations : date limite et état en couleur
* Distributeurs et Réassort : aide plus courte

Seul l'affichage change : aucune donnée n'est créée ni modifiée.
    """,
    'author': 'DSM Librairie',
    # purchase_stock : date prévue et quantités reçues des lignes d'achat
    'depends': ['dsm_book_supplier', 'purchase_stock'],
    'data': [
        'views/product_template_views.xml',
    ],
    'installable': True,
    'license': 'LGPL-3',
}
