# DSM — Commandes Clients (Odoo 18)

Module de gestion des **commandes clients** de la librairie DSM, **hors
fournitures scolaires** (le module `dsm_school_supply_orders` reste dédié aux
commandes scolaires). Pensé pour les commandes courantes tout au long de
l'année : un client commande un ou plusieurs articles ; dès leur réception,
ils sont réservés pour lui et il est prévenu par WhatsApp.

## Fonctionnalités

- Un client peut passer **plusieurs commandes** ; une commande contient
  **1 à N articles**.
- **Validation d'une commande** → le client reçoit un **WhatsApp** avec le
  numéro de commande et la liste des articles.
- **À chaque réception** de marchandises (bon de réception validé), le système
  vérifie si des articles reçus correspondent à des **commandes clients en
  attente**.
- Si oui, une **alerte** s'affiche (rattachée à la réception) proposant de
  **réserver** les articles reçus pour les clients concernés (allocation FIFO,
  quantités ajustables).
- En plus de cette alerte automatique, un **menu dédié « Articles reçus à
  affecter »** permet, à tout moment, de lister les articles **disponibles en
  stock** correspondant à des commandes en attente et de les réserver
  manuellement (même logique FIFO et notification WhatsApp).
- Après réservation : création d'un **bon de livraison de réservation** par
  commande et **WhatsApp automatique** au client (articles reçus + référence
  de retrait).

## Workflow détaillé

```
Brouillon ──(Valider)──► Confirmée ──(réception + réservation)──► Partielle
                              │                                       │
                              └───────────► Prête (à retirer) ◄───────┘
                                                   │
                                           (Marquer livrée)
                                                   ▼
                                                Livrée
```

## États d'une commande

| État        | Signification                                        |
|-------------|------------------------------------------------------|
| Brouillon   | Saisie en cours                                      |
| Confirmée   | Validée, client notifié, en attente de réception     |
| Partielle   | Une partie des articles a été reçue/réservée         |
| Prête       | Tous les articles sont réservés, à retirer           |
| Livrée      | Articles remis au client                             |
| Annulée     | Commande annulée                                     |

## Configuration WhatsApp

**Ventes → Configuration → Paramètres → DSM WhatsApp**

Trois modes (paramètre `dsm_whatsapp.provider`) :

1. **Journalisation** (`log`, défaut) — aucun envoi externe. Les messages sont
   enregistrés dans *Messages WhatsApp* et dans le chatter. Le module
   fonctionne immédiatement, l'envoi réel peut être activé plus tard.
2. **Meta WhatsApp Cloud API** (`meta`) — renseigner *Phone Number ID* et
   *Access Token* (API officielle de Meta, `graph.facebook.com`).
3. **Webhook générique** (`generic`) — une URL appelée en `POST` avec un corps
   JSON `{"phone": "...", "message": "..."}` (utile pour relier un service
   WhatsApp tiers existant).

Indicatif pays par défaut : `212` (Maroc) — les numéros locaux `0XXXXXXXXX`
sont convertis en `212XXXXXXXXX`. Le numéro utilisé est le **mobile** du client,
sinon son **téléphone**.

> Un échec d'envoi n'interrompt jamais le flux métier : il est journalisé avec
> l'état « Erreur » dans *Messages WhatsApp*.

## Installation

1. Copier `dsm_customer_orders/` dans le répertoire des addons Odoo.
2. Mettre à jour la liste des applications.
3. Installer **DSM - Commandes Clients**.

Dépendances : `sale_management`, `stock`, `mail`, `contacts`, `base_setup`.

## Droits d'accès

- **Vendeur** : créer / modifier les commandes.
- **Responsable des ventes** : + suppression, journal WhatsApp, configuration.
- **Utilisateur du stock** : déclenche l'alerte de réservation à la réception.
