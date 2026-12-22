{
    'name': 'DSM - Lier la facture de réception au bon de commande',
    'version': '18.0.1.0.0',
    'category': 'Purchase',
    'summary': "Relie les lignes de la facture créée par un bon de réception "
               "(book_stock) aux lignes du bon de commande",
    'description': """
Le module book_stock crée une facture fournisseur à la validation d'un bon de
réception (BRE/...), mais sans relier ses lignes au bon de commande. Le bon
reste donc « à facturer » avec 0 facturé, et « Créer une facture » risque de
facturer une deuxième fois.

Ce module repère, pour chaque livre reçu, la ligne de commande que book_stock
utilise (le mouvement de réception en attente le plus ancien chez ce
fournisseur), puis remplit purchase_line_id sur la ligne de facture en
brouillon. Le bon affiche alors la quantité facturée.

Les livres reçus sans commande restent sans lien. Aucune facture existante
n'est modifiée.
    """,
    'author': 'DSM Librairie',
    'depends': ['book_stock', 'purchase_stock'],
    'data': [],
    'installable': True,
    'license': 'LGPL-3',
}
