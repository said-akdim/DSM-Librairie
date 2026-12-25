{
    'name': 'DSM - Codes articles à 13 chiffres',
    'version': '18.0.1.1.0',
    'category': 'Inventory',
    'summary': "Refuse un code-barres ou une référence interne qui n'a pas exactement 13 chiffres",
    'description': """
À la création, à la modification et à l'import d'un article, le code-barres et
la référence interne doivent contenir exactement 13 chiffres.

* Un champ vide reste accepté
* Les services (acompte, remise, pourboire...) ne sont pas contrôlés
* Les anciens articles restent modifiables tant que leur code n'est pas changé
* Les références « -12345 » fabriquées par les imports de livres sont
  remplacées par le code-barres complet
* À la réception, une référence non conforme du fichier CSV est ignorée et
  notée dans l'historique du bon ; le reste du bon est validé
* À l'import CSV d'une réception, toutes les lignes au code non conforme sont
  signalées en une fois, avant toute création
    """,
    'author': 'DSM Librairie',
    'depends': ['product', 'book_stock'],
    'data': [],
    'installable': True,
    'license': 'LGPL-3',
}
