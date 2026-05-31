---
title: Architecture Technique
order: 3
description: Cartographier les composants, technologies et interfaces du système
---

## De quel type d'application s'agit-il ?

Application web, application mobile, API REST/GraphQL, microservices, monolithe, application desktop, système embarqué, pipeline de données... ?

## Quels sont les composants principaux du système ?

Frontend, backend, base de données, services tiers, files de messages, caches, CDN... Décrivez comment ils s'articulent entre eux.

**Exemple :** "Frontend React → API Node.js → PostgreSQL + Redis pour le cache → S3 pour les fichiers"

## Quelles technologies et frameworks principaux utilisez-vous ?

Langages, frameworks, librairies majeures, version des composants clés si connue.

## Le système s'intègre-t-il avec des services ou systèmes tiers ?

Paiement (Stripe, PayPal), identité (SSO, Active Directory, OAuth), services cloud (stockage, email, SMS), ERP/CRM, APIs partenaires... ?

## Comment le réseau est-il segmenté ? Y a-t-il des zones DMZ, VPN, ou des flux réseau particuliers ?

Accès depuis Internet, réseau interne uniquement, VPN obligatoire, reverse proxy, WAF... ?
