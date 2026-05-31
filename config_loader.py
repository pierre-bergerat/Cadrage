import re
from pathlib import Path

import yaml


def _parse_frontmatter(text: str) -> tuple[dict, str]:
    match = re.match(r"^---\n(.*?)\n---\n", text, re.DOTALL)
    if match:
        meta = yaml.safe_load(match.group(1)) or {}
        body = text[match.end() :]
        return meta, body
    return {}, text


def _parse_questions(body: str) -> list[dict]:
    questions = []
    # Split on H2 headings (## Question text)
    parts = re.split(r"\n## ", "\n" + body)
    for part in parts:
        part = part.strip()
        if not part:
            continue
        lines = part.split("\n", 1)
        question_text = lines[0].strip()
        hint = lines[1].strip() if len(lines) > 1 else ""
        if question_text:
            questions.append({"text": question_text, "hint": hint})
    return questions


def load_categories(config_dir: str = "config") -> list[dict]:
    path = Path(config_dir) / "categories"
    categories = []
    for f in sorted(path.glob("*.md")):
        text = f.read_text(encoding="utf-8")
        meta, body = _parse_frontmatter(text)
        categories.append(
            {
                "title": meta.get("title", f.stem),
                "order": meta.get("order", 99),
                "description": meta.get("description", ""),
                "questions": _parse_questions(body),
            }
        )
    return sorted(categories, key=lambda c: c["order"])


def load_system_prompt(config_dir: str = "config") -> str:
    text = (Path(config_dir) / "system_prompt.md").read_text(encoding="utf-8")
    _, body = _parse_frontmatter(text)
    return body.strip()


def load_report_template(config_dir: str = "config") -> str:
    text = (Path(config_dir) / "report_template.md").read_text(encoding="utf-8")
    _, body = _parse_frontmatter(text)
    return body.strip()
