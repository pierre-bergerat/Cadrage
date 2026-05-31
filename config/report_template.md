# Rapport de Cadrage Sécurité — {{nom_projet}}

**Date :** {{date}}
**Statut :** Brouillon — à valider par l'équipe sécurité

---

## 1. Contexte du Projet

### Description

{{description_projet}}

### Environnement et phase

{{environnement_phase}}

---

## 2. Cartographie des Données

### Types de données traitées

{{types_donnees}}

### Flux de données

```mermaid
flowchart LR
    {{flux_donnees_mermaid}}
```

### Niveaux de sensibilité

{{sensibilite_donnees}}

---

## 3. Architecture Technique

### Vue d'ensemble

{{description_architecture}}

### Diagramme d'architecture

```mermaid
flowchart TD
    {{architecture_mermaid}}
```

### Composants et technologies

{{composants_technologies}}

---

## 4. Accès et Authentification

### Modèle d'accès

{{modele_acces}}

### Gestion des identités

{{gestion_identites}}

---

## 5. Conformité et Réglementation

### Réglementations applicables

{{reglementations}}

### Niveau de maturité actuel

{{maturite_securite}}

---

## 6. Risques Identifiés

| Risque | Probabilité | Impact | Priorité |
|--------|-------------|--------|----------|
| {{risques_tableau}} |

---

## 7. Recommandations

### Court terme (< 3 mois)

{{recommandations_court_terme}}

### Moyen terme (3–12 mois)

{{recommandations_moyen_terme}}

### Long terme (> 12 mois)

{{recommandations_long_terme}}

---

## 8. Prochaines Étapes

{{prochaines_etapes}}

---

*Rapport généré par l'Agent de Cadrage Sécurité*
