{
    'name': 'DSM - Écoles adoptantes par année scolaire',
    'version': '18.0.1.0.0',
    'category': 'Inventory',
    'summary': "Affiche les écoles adoptantes d'un livre sous forme de tableau, année par année",
    'description': """
L'onglet « Écoles adoptantes » de la fiche livre affiche un tableau
Année scolaire | École | Ville | Niveau | État de la liste,
l'année la plus récente en haut.

Le tableau se remplit à partir des listes scolaires existantes : rien n'est à
saisir sur la fiche livre, et aucune donnée n'est créée ni modifiée.
    """,
    'author': 'DSM Librairie',
    'depends': ['listes_scolaires_odoo'],
    'data': [
        'views/product_template_views.xml',
    ],
    'installable': True,
    'license': 'LGPL-3',
}
