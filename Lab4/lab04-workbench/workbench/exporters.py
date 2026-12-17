"""Перетворення результатів команди на артефакти етапу 6 «Розгортання».

Артефакт варіанта 15 - файл .github/workflows/ci.yml. Його кладуть у корінь
репозиторію, і GitHub Actions виконує його на наступних push і pull request.
"""

import io
import json
import re
import zipfile
from datetime import date
from pathlib import Path

WORKFLOWS_DIR = ".github/workflows"
DEFAULT_FILE = "ci.yml"
UNSAFE = re.compile(r"[^A-Za-z0-9._-]+")


def workflow_file_name(name: str | None) -> str:
    """Безпечне ім'я файла для .github/workflows: без каталогів, з розширенням .yml."""
    base = Path(str(name or "").replace("\\", "/")).name
    base = UNSAFE.sub("-", base).strip(".-")
    if not base:
        return DEFAULT_FILE
    return base if base.endswith((".yml", ".yaml")) else f"{base}.yml"


def workflow_path(file_name: str) -> str:
    return f"{WORKFLOWS_DIR}/{workflow_file_name(file_name)}"


def to_workflow_zip(yaml_text: str, file_name: str) -> bytes:
    """ZIP, який розпаковують у корінь репозиторію: .github/workflows/<file>."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(workflow_path(file_name), yaml_text)
    return buffer.getvalue()


def slugify(title: str) -> str:
    """Безпечне ім'я нотатки: літери (зокрема кирилиця), цифри, пробіли, крапки, дефіси.

    Крапка лишається всередині назви (Python 3.12), але не на початку чи в кінці.
    """
    cleaned = re.sub(r"[^\w\s.-]", "", title, flags=re.UNICODE)
    cleaned = re.sub(r"\.{2,}", ".", re.sub(r"\s+", " ", cleaned))
    return cleaned[:80].strip(" .") or "workflow"


def _bullets(items: list[str], empty: str = "немає") -> list[str]:
    return [f"- {item}" for item in items] or [f"- {empty}"]


def to_vault_note(
    *,
    run_id: str,
    reviewer: str,
    request: str,
    yaml_text: str,
    state: dict,
    sources: list[str],
    edited: bool = False,
) -> str:
    """Нотатка для бази знань: погоджений workflow, рецензії і пов'язані правила."""
    draft = state.get("draft") or {}
    sec = state.get("security_review") or {}
    cost = state.get("cost_review") or {}
    verdict = state.get("verdict") or {}
    file_name = workflow_file_name(draft.get("file_name"))
    findings = sec.get("findings", [])
    # json.dumps дає коректний рядок YAML у лапках: ім'я з лапками не зламає frontmatter
    front = [
        "---",
        "tags: [github-actions, ci-cd, generated, approved]",
        f"source: {json.dumps(f'workbench run {run_id}')}",
        f"approved_by: {json.dumps(reviewer, ensure_ascii=False)}",
        f"updated: {date.today().isoformat()}",
        "---",
    ]
    body = [
        f"# Workflow {file_name}",
        "",
        "## Призначення",
        "",
        request,
        "",
        "## Workflow",
        "",
        f"Файл у репозиторії: `{workflow_path(file_name)}`."
        + (" Перед збереженням workflow відредаговано людиною." if edited else ""),
        "",
        "```yaml",
        yaml_text.rstrip(),
        "```",
        "",
        "## Рішення і припущення",
        "",
        *_bullets(draft.get("design_notes", [])),
        *[f"- Припущення: {a}" for a in draft.get("assumptions", [])],
        "",
        "## Рецензії",
        "",
        f"- Безпека: зауважень {len(findings)}, "
        f"з них high: {sum(f.get('severity') == 'high' for f in findings)}.",
        *[
            f"  - {f.get('severity')}: {f.get('issue')} → {f.get('recommendation')}"
            for f in findings
        ],
        f"- Вартість: оцінка {cost.get('estimated_minutes_per_run', '?')} хв на запуск.",
        *[
            f"  - {f.get('impact')}: {f.get('issue')} → {f.get('recommendation')}"
            for f in cost.get("findings", [])
        ],
        f"- Рішення DevOps lead: {verdict.get('decision', '?')} після "
        f"{state.get('drafts', '?')} чернеток; погодив {reviewer}.",
        "",
        "## Пов'язані нотатки",
        "",
        *_bullets([f"[[{s}]]" for s in sources]),
    ]
    return "\n".join(front + body) + "\n"


def save_to_vault(vault: Path, note_text: str, title: str, folder: str = "Inbox") -> Path:
    """Пише нотатку лише в підпапку сховища і ніколи не перезаписує наявну."""
    vault = Path(vault).resolve()
    target_dir = (vault / folder).resolve()
    if target_dir == vault or not target_dir.is_relative_to(vault):
        raise ValueError("folder outside the vault")
    target_dir.mkdir(parents=True, exist_ok=True)
    base, n = slugify(title), 1
    while True:
        path = target_dir / (f"{base}.md" if n == 1 else f"{base} ({n}).md")
        try:
            with open(path, "x", encoding="utf-8") as f:  # "x": помилка, якщо файл є
                f.write(note_text)
            return path
        except FileExistsError:
            n += 1
