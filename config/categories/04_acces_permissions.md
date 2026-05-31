---
title: Accès et Permissions
order: 4
description: Comprendre comment les utilisateurs s'authentifient et ce qu'ils peuvent faire
---

## Comment les utilisateurs s'authentifient-ils ?

Login/mot de passe, SSO (Single Sign-On), authentification multi-facteurs (MFA), certificats, clés API, OAuth/OIDC... ?

## Existe-t-il différents niveaux de droits ou rôles dans l'application ?

Administrateur, opérateur, lecteur seul, super-admin... ? Comment ces rôles sont-ils attribués et révoqués ?

## Comment les accès privilégiés (admin, DBA, DevOps) sont-ils gérés ?

Comptes nominatifs ou partagés ? Traçabilité des actions ? Gestion des secrets et mots de passe (coffre-fort, rotation...) ?

## Des accès depuis l'extérieur de l'organisation sont-ils nécessaires ?

Télétravail, prestataires, clients, partenaires ? Via VPN, accès direct, bastion host ?

## Comment les secrets et clés d'API sont-ils gérés dans le projet ?

Stockage des clés API, mots de passe de base de données, certificats... Variables d'environnement, coffre-fort (Vault, AWS Secrets Manager), fichiers de config... ?
