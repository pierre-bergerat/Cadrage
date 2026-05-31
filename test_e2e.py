#!/usr/bin/env python3
"""
Simulation complète du wizard de cadrage sécurité.
Teste config_loader, évaluation LLM et transitions d'état sans UI Chainlit.
"""

import asyncio
import os
import re
import sys
from dotenv import load_dotenv
from openai import AsyncOpenAI
from config_loader import load_categories, load_system_prompt, load_report_template

load_dotenv()

_client = AsyncOpenAI(
    api_key=os.getenv("OPENAI_API_KEY", "none"),
    base_url=os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1"),
)
_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
_EVAL_TEMP = float(os.getenv("EVAL_TEMPERATURE", "0"))

_EVAL_SYSTEM = (
    "You are evaluating whether a user's answer is precise enough to document a security requirement. "
    "Reply ONLY with one of these two formats — nothing else:\n"
    "SUFFICIENT: <one short sentence in French confirming what you understood>\n"
    "INSUFFICIENT: <one short follow-up question in French to get a more precise answer>"
)

# ---------------------------------------------------------------------------
# Réponses simulées — mélange de bonnes réponses et de réponses volontairement
# vagues pour tester le mécanisme de clarification
# ---------------------------------------------------------------------------

_MOCK_ANSWERS = [
    # --- Contexte du Projet ---
    "Application web de gestion des habilitations pour 300 employés d'une banque régionale.",
    "300 employés internes répartis en 3 profils : agents (250), managers (45), administrateurs IT (5).",
    "Cloud privé OVH, infrastructure gérée par la DSI.",
    "En développement, mise en production prévue dans 4 mois.",
    # --- Données Traitées ---
    "Données RH : noms, prénoms, postes, niveaux d'habilitation, historique des accès.",
    "Oui.",  # vague — doit déclencher une clarification
    "Environ 300 enregistrements employés, conservation 5 ans après départ.",
    "Saisie via interface web, synchronisation quotidienne avec l'Active Directory RH.",
    # --- Architecture Technique ---
    "Application web mono-page avec API REST.",
    "Frontend React, backend FastAPI (Python), base de données PostgreSQL, authentification via Azure AD.",
    "Python 3.11, FastAPI, React 18, PostgreSQL 15, Docker.",
    "Azure AD pour l'authentification SSO, service de mail SMTP interne pour les notifications.",
    "Réseau interne uniquement, accès via VPN obligatoire, reverse proxy Nginx.",
    # --- Accès et Permissions ---
    "SSO via Azure AD avec MFA obligatoire pour tous les utilisateurs.",
    "Trois rôles : lecteur (consultation uniquement), validateur (peut approuver des habilitations), administrateur (gestion complète).",
    "sais pas",  # vague — doit déclencher une clarification
    "Non, accès uniquement depuis le réseau interne ou via VPN.",
    "Secrets gérés via Azure Key Vault, rotation automatique des clés tous les 90 jours.",
    # --- Conformité et Réglementation ---
    "RGPD (données RH des employés), politique interne de sécurité bancaire.",
    "Pas encore d'audit spécifique sur ce projet, mais un pentest global de l'infrastructure a été réalisé il y a 18 mois.",
    "Criticité haute : une indisponibilité de plus de 4h bloque les onboardings. PRA existant avec RTO 2h.",
    "Les contrats clients imposent ISO 27001, en cours de certification.",
]

_CLARIFICATIONS = {
    # réponses de clarification pour les questions vagues
    "Oui.": "Il s'agit de données personnelles des employés (noms, postes), pas de données sensibles au sens strict du RGPD (pas de santé, biométrie ou données judiciaires).",
    "sais pas": "Les comptes admin sont nominatifs, actions tracées dans des logs conservés 1 an. Pas de coffre-fort de mots de passe pour l'instant, gestion manuelle.",
}

# ---------------------------------------------------------------------------
# Logique d'évaluation (miroir de app.py)
# ---------------------------------------------------------------------------

async def evaluate_answer(question: dict, user_answer: str) -> tuple[bool, str]:
    resp = await _client.chat.completions.create(
        model=_MODEL,
        temperature=_EVAL_TEMP,
        messages=[
            {"role": "system", "content": _EVAL_SYSTEM},
            {
                "role": "user",
                "content": (
                    f"Security requirement question: {question['text']}\n"
                    f"User's answer: {user_answer}\n\n"
                    "Is the answer precise enough? Reply with SUFFICIENT or INSUFFICIENT."
                ),
            },
        ],
    )
    raw = resp.choices[0].message.content.strip()
    if re.search(r"\bSUFFICIENT\b", raw, re.IGNORECASE) and not re.search(
        r"\bINSUFFICIENT\b", raw, re.IGNORECASE
    ):
        m = re.search(r"\bSUFFICIENT\b\s*:?\s*(.+)", raw, re.IGNORECASE | re.DOTALL)
        return True, m.group(1).strip() if m else "OK."
    else:
        m = re.search(r"\bINSUFFICIENT\b\s*:?\s*(.+)", raw, re.IGNORECASE | re.DOTALL)
        return False, (m.group(1).strip() if m else raw.strip()) or "Pouvez-vous préciser ?"


# ---------------------------------------------------------------------------
# Simulation
# ---------------------------------------------------------------------------

GREEN  = "\033[92m"
YELLOW = "\033[93m"
RED    = "\033[91m"
CYAN   = "\033[96m"
BOLD   = "\033[1m"
RESET  = "\033[0m"


async def run() -> None:
    categories = load_categories()
    system_prompt = load_system_prompt()
    template = load_report_template()

    total_q = sum(len(c["questions"]) for c in categories)
    answers: dict = {}
    answer_idx = 0
    stats = {"sufficient": 0, "clarified": 0, "forced": 0}

    print(f"\n{BOLD}=== SIMULATION CADRAGE SÉCURITÉ ==={RESET}")
    print(f"Modèle : {_MODEL}  |  {len(categories)} catégories  |  {total_q} questions\n")

    for cat in categories:
        print(f"\n{BOLD}{CYAN}━━━ {cat['title']} ━━━{RESET}")
        answers[cat["title"]] = {}

        for question in cat["questions"]:
            mock_answer = _MOCK_ANSWERS[answer_idx] if answer_idx < len(_MOCK_ANSWERS) else "Non renseigné."
            answer_idx += 1

            print(f"\n  {BOLD}Q :{RESET} {question['text']}")
            print(f"  {BOLD}R :{RESET} {mock_answer}")

            clarification_count = 0
            current_answer = mock_answer

            while True:
                if clarification_count >= 2:
                    print(f"  {YELLOW}→ Auto-accepté après 2 clarifications{RESET}")
                    stats["forced"] += 1
                    break

                is_ok, response = await evaluate_answer(question, current_answer)

                if is_ok:
                    print(f"  {GREEN}✓ SUFFISANT{RESET} : {response}")
                    if clarification_count > 0:
                        stats["clarified"] += 1
                    else:
                        stats["sufficient"] += 1
                    break
                else:
                    clarification_count += 1
                    print(f"  {YELLOW}↩ CLARIFICATION {clarification_count}/2{RESET} : {response}")
                    # Fournir la clarification mockée si dispo, sinon générique
                    clarif = _CLARIFICATIONS.get(
                        mock_answer,
                        "Précision supplémentaire : le projet suit les standards internes de sécurité bancaire.",
                    )
                    print(f"  {BOLD}R+ :{RESET} {clarif}")
                    current_answer = f"{current_answer} | {clarif}"

            answers[cat["title"]][question["text"]] = current_answer

    answered = sum(len(v) for v in answers.values())
    print(f"\n{BOLD}━━━ RÉSULTAT ━━━{RESET}")
    print(f"  {GREEN}✓{RESET} Directement suffisants : {stats['sufficient']}")
    print(f"  {YELLOW}↩{RESET} Acceptés après clarification : {stats['clarified']}")
    print(f"  {RED}!{RESET} Auto-acceptés (max atteint)  : {stats['forced']}")
    print(f"  Total : {answered}/{total_q} réponses collectées")

    # Test config_loader
    print(f"\n{BOLD}━━━ CONFIG ━━━{RESET}")
    print(f"  system_prompt  : {len(system_prompt)} caractères — {GREEN}OK{RESET}")
    print(f"  report_template : {len(template)} caractères — {GREEN}OK{RESET}")

    if stats["forced"] > 0:
        print(f"\n{YELLOW}⚠ {stats['forced']} question(s) auto-acceptée(s) — vérifier les réponses mockées.{RESET}")

    if answered < total_q:
        print(f"\n{RED}✗ Seulement {answered}/{total_q} réponses — vérifier le flux.{RESET}")
        sys.exit(1)

    print(f"\n{GREEN}{BOLD}✅ Wizard OK.{RESET}")

    # -----------------------------------------------------------------------
    # Génération du rapport
    # -----------------------------------------------------------------------
    print(f"\n{BOLD}━━━ GÉNÉRATION DU RAPPORT ━━━{RESET}")
    print("  En cours (streaming)...\n")

    answers_text = "\n".join(
        f"\n### {cat}\n" + "\n".join(f"- **{q}** : {a}" for q, a in qs.items())
        for cat, qs in answers.items()
    )
    prompt = (
        f"À partir des réponses collectées lors d'un entretien de cadrage sécurité, "
        f"génère un rapport complet en Markdown.\n\n"
        f"Utilise cette structure comme base :\n{template}\n\n"
        f"Réponses collectées :\n{answers_text}\n\n"
        f"Instructions :\n"
        f"- Remplace tous les champs {{{{...}}}} par le contenu approprié.\n"
        f"- Génère des diagrammes Mermaid pertinents (architecture, flux de données).\n"
        f"- Identifie les risques dans le tableau avec une priorité Haute/Moyenne/Faible.\n"
        f"- Rédige des recommandations concrètes et priorisées.\n"
        f"- Date du rapport : {__import__('datetime').datetime.now().strftime('%d/%m/%Y')}"
    )

    stream = await _client.chat.completions.create(
        model=_MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt},
        ],
        stream=True,
    )

    report_content = ""
    async for chunk in stream:
        token = chunk.choices[0].delta.content or ""
        report_content += token
        print(token, end="", flush=True)

    print()  # newline après le stream

    # Sauvegarde
    from pathlib import Path
    from datetime import datetime
    Path("output").mkdir(exist_ok=True)
    out_path = Path("output") / f"cadrage_test_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
    out_path.write_text(report_content, encoding="utf-8")

    print(f"\n{GREEN}{BOLD}✅ Rapport sauvegardé : {out_path}{RESET}")


if __name__ == "__main__":
    asyncio.run(run())
