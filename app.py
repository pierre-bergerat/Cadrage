import os
import re
from datetime import datetime
from pathlib import Path

import chainlit as cl
from dotenv import load_dotenv
from openai import AsyncOpenAI

from config_loader import load_categories, load_report_template, load_system_prompt

load_dotenv()

# ---------------------------------------------------------------------------
# LLM client (async — partagé entre toutes les sessions)
# ---------------------------------------------------------------------------

_client = AsyncOpenAI(
    api_key=os.getenv("OPENAI_API_KEY", "none"),
    base_url=os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1"),
)
_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
_EVAL_TEMP = float(os.getenv("EVAL_TEMPERATURE", "0"))

# ---------------------------------------------------------------------------
# Config (chargée une fois au démarrage, commune à toutes les sessions)
# ---------------------------------------------------------------------------

_CATEGORIES = load_categories()
_SYSTEM_PROMPT = load_system_prompt()
_REPORT_TEMPLATE = load_report_template()
_TOTAL_Q = sum(len(c["questions"]) for c in _CATEGORIES)

# ---------------------------------------------------------------------------
# Évaluation des réponses
# ---------------------------------------------------------------------------

_EVAL_SYSTEM = (
    "You are evaluating whether a user's answer is precise enough to document a security requirement. "
    "Be lenient: if the answer provides meaningful information, even if incomplete, consider it SUFFICIENT. "
    "Only ask for clarification if the answer is truly vague (e.g. 'yes', 'no', 'I don't know') "
    "or missing a critical piece of information.\n"
    "Reply ONLY with one of these two formats — nothing else:\n"
    "SUFFICIENT: <one short sentence in French confirming what you understood>\n"
    "INSUFFICIENT: <one specific follow-up question in French targeting exactly what is missing>"
)


async def _evaluate_answer(question: dict, user_answer: str) -> tuple[bool, str]:
    """Returns (is_sufficient, ack_or_followup)."""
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
        return True, m.group(1).strip() if m else "Merci pour cette information."
    else:
        m = re.search(r"\bINSUFFICIENT\b\s*:?\s*(.+)", raw, re.IGNORECASE | re.DOTALL)
        text = m.group(1).strip() if m else raw.strip()
        return False, text or "Pouvez-vous préciser votre réponse ?"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _format_answers(answers: dict) -> str:
    lines = []
    for cat in _CATEGORIES:
        cat_answers = answers.get(cat["title"], {})
        if cat_answers:
            lines.append(f"\n### {cat['title']}")
            for q, a in cat_answers.items():
                lines.append(f"- **{q}** : {a}")
    return "\n".join(lines) if lines else "Aucune réponse."


def _count_answered(answers: dict) -> int:
    return sum(len(v) for v in answers.values())


def _build_question_msg(cat_idx: int, q_idx: int, answered: int, ack: str | None = None) -> str:
    cat = _CATEGORIES[cat_idx]
    question = cat["questions"][q_idx]

    parts = []
    if ack:
        parts.append(f"✅ {ack}")

    if q_idx == 0:
        parts.append(f"\n---\n\n### {cat['title']} ({cat_idx + 1}/{len(_CATEGORIES)})")
        if cat["description"]:
            parts.append(f"*{cat['description']}*")

    parts.append(f"\n**{question['text']}**")
    if question["hint"]:
        parts.append(question["hint"])

    parts.append(f"\n`{answered + 1} / {_TOTAL_Q}`")
    return "\n\n".join(parts)


# ---------------------------------------------------------------------------
# Génération du rapport (streaming)
# ---------------------------------------------------------------------------


async def _stream_report(answers: dict) -> str:
    answers_text = _format_answers(answers)
    prompt = (
        f"À partir des réponses collectées lors d'un entretien de cadrage sécurité, "
        f"génère un rapport complet en Markdown.\n\n"
        f"Utilise cette structure comme base :\n{_REPORT_TEMPLATE}\n\n"
        f"Réponses collectées :\n{answers_text}\n\n"
        f"Instructions :\n"
        f"- Remplace tous les champs {{{{...}}}} par le contenu approprié.\n"
        f"- Génère des diagrammes Mermaid pertinents (architecture, flux de données).\n"
        f"- Identifie les risques dans le tableau avec une priorité Haute/Moyenne/Faible.\n"
        f"- Rédige des recommandations concrètes et priorisées.\n"
        f"- Date du rapport : {datetime.now().strftime('%d/%m/%Y')}"
    )

    msg = cl.Message(content="")
    await msg.send()

    stream = await _client.chat.completions.create(
        model=_MODEL,
        messages=[
            {"role": "system", "content": _SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        stream=True,
    )

    full_content = ""
    async for chunk in stream:
        token = chunk.choices[0].delta.content or ""
        full_content += token
        await msg.stream_token(token)

    await msg.update()
    return full_content


# ---------------------------------------------------------------------------
# Chainlit handlers
# ---------------------------------------------------------------------------


@cl.on_chat_start
async def on_chat_start() -> None:
    cl.user_session.set("cat_idx", 0)
    cl.user_session.set("q_idx", 0)
    cl.user_session.set("answers", {})
    cl.user_session.set("clarification_count", 0)
    cl.user_session.set("pending_answer", None)

    cat_list = "\n".join(
        f"**{i + 1}. {c['title']}** — {c['description']}"
        for i, c in enumerate(_CATEGORIES)
    )
    first_q = _CATEGORIES[0]["questions"][0]

    intro = (
        f"Bonjour ! Je suis votre agent de cadrage sécurité.\n\n"
        f"Je vais vous guider à travers **{_TOTAL_Q} questions** réparties en "
        f"**{len(_CATEGORIES)} catégories** :\n\n"
        f"{cat_list}\n\n"
        f"---\n\n"
        f"Commençons par la première catégorie : **{_CATEGORIES[0]['title']}**\n\n"
        f"**{first_q['text']}**\n\n"
        f"{first_q['hint']}\n\n"
        f"`1 / {_TOTAL_Q}`"
    )
    await cl.Message(content=intro).send()


@cl.on_message
async def on_message(message: cl.Message) -> None:
    cat_idx: int = cl.user_session.get("cat_idx")
    q_idx: int = cl.user_session.get("q_idx")
    answers: dict = cl.user_session.get("answers")
    clarification_count: int = cl.user_session.get("clarification_count")
    pending_answer: str | None = cl.user_session.get("pending_answer")

    cat = _CATEGORIES[cat_idx]
    question = cat["questions"][q_idx]

    # Accumule toutes les réponses données pour cette question
    full_answer = (
        f"{pending_answer} | {message.content}" if pending_answer else message.content
    )

    # Toujours évaluer — auto-accepter uniquement après 2 clarifications sans succès
    if clarification_count >= 2:
        is_sufficient, ack = True, "Merci pour ces précisions."
    else:
        async with cl.Step(name="Analyse de la réponse", type="tool", show_input=False) as step:
            is_sufficient, ack = await _evaluate_answer(question, full_answer)
            step.output = ack

    if is_sufficient:
        # Sauvegarde
        cat_key = cat["title"]
        if cat_key not in answers:
            answers[cat_key] = {}
        answers[cat_key][question["text"]] = full_answer
        cl.user_session.set("answers", answers)
        cl.user_session.set("clarification_count", 0)
        cl.user_session.set("pending_answer", None)

        # Avancement
        q_idx += 1
        if q_idx >= len(cat["questions"]):
            q_idx = 0
            cat_idx += 1
        cl.user_session.set("cat_idx", cat_idx)
        cl.user_session.set("q_idx", q_idx)

        if cat_idx >= len(_CATEGORIES):
            # Toutes les questions répondues — génération du rapport
            await cl.Message(
                content=(
                    f"✅ {ack}\n\n---\n\n"
                    f"**{_TOTAL_Q} / {_TOTAL_Q} questions collectées.**\n\n"
                    f"Génération du rapport de cadrage sécurité en cours…"
                )
            ).send()

            report_content = await _stream_report(answers)

            # Sauvegarde fichier
            Path("output").mkdir(exist_ok=True)
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            out_path = Path("output") / f"cadrage_{timestamp}.md"
            out_path.write_text(report_content, encoding="utf-8")

            await cl.Message(
                content="Rapport généré. Téléchargez-le ci-dessous.",
                elements=[
                    cl.File(
                        name=out_path.name,
                        path=str(out_path),
                        display="inline",
                    )
                ],
            ).send()
        else:
            answered = _count_answered(answers)
            content = _build_question_msg(cat_idx, q_idx, answered, ack)
            await cl.Message(content=content).send()

    else:
        # Clarification — on mémorise la réponse partielle et on incrémente le compteur
        cl.user_session.set("pending_answer", full_answer)
        cl.user_session.set("clarification_count", clarification_count + 1)
        await cl.Message(content=ack).send()
