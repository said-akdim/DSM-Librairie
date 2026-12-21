{
    'name': 'DSM - Verrouillage auto des bons de commande reçus',
    'version': '18.0.1.0.0',
    'category': 'Purchase',
    'summary': "Verrouille un bon de commande fournisseur dès que tout est reçu",
    'description': """
Un bon de commande fournisseur reste à l'état « Bon de commande » même quand
toute la marchandise est reçue. Les compteurs de commandes en cours le
comptent alors indéfiniment.

Ce module :

- verrouille automatiquement le bon (état « Verrouillé ») quand la dernière
  réception est validée et que chaque ligne d'article a Reçu >= Quantité ;
- ajoute une action « Verrouiller les bons entièrement reçus » (liste des bons
  et menu Achats > Commandes) pour traiter les bons déjà concernés.

Un bon verrouillé peut toujours être facturé, et « Déverrouiller » le remet à
l'état précédent. Aucune facture n'est créée ni modifiée.
    """,
    'author': 'DSM Librairie',
    'depends': ['purchase_stock'],
    'data': [
        'data/server_actions.xml',
    ],
    'installable': True,
    'license': 'LGPL-3',
}
