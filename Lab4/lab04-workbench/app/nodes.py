"""Детерміновані вузли графа: перевірки і маршрутизація без LLM."""

import re

import yaml
from google.adk import Context, Event

MAX_DRAFTS = 3  # скільки разів pipeline_writer може переписати workflow
MIN_REQUEST_CHARS = 15
MAX_REQUEST_CHARS = 2000
# Версія дії: тег релізу (v4, v4.2, 1.2.3) або повний SHA коміту
PINNED_REF = re.compile(r"^(v?\d+(\.\d+){0,2}|[0-9a-f]{40})$")
FENCE = re.compile(r"^\s*```[\w-]*\s*\n(.*?)\n\s*```\s*$", re.S)


def as_text(node_input) -> str:
    """Перше повідомлення графа надходить як types.Content, а не рядок."""
    if hasattr(node_input, "parts"):
        return "".join(p.text or "" for p in node_input.parts or [])
    return str(node_input or "")


def clean_yaml(text: str) -> str:
    """Прибирає Markdown-огородження ```yaml ... ```, якщо модель їх додала."""
    match = FENCE.match(text or "")
    return (match.group(1) if match else text or "").strip() + "\n"


def parse_workflow(text: str):
    """YAML -> dict або піднімає yaml.YAMLError."""
    return yaml.safe_load(clean_yaml(text))


def triggers(doc: dict):
    """YAML 1.1 читає ключ `on` як булеве True, тому шукаємо обидва варіанти."""
    return doc.get("on", doc.get(True))


def action_refs(doc: dict) -> list[tuple[str, str]]:
    """Усі посилання uses: (де, значення) - кроки і багаторазові workflow."""
    refs = []
    jobs = doc.get("jobs")
    if not isinstance(jobs, dict):
        jobs = {}
    for job_id, job in jobs.items():
        if not isinstance(job, dict):
            continue
        if "uses" in job:
            refs.append((f"job {job_id}", str(job["uses"])))
        for i, step in enumerate(job.get("steps") or [], 1):
            if isinstance(step, dict) and "uses" in step:
                refs.append((f"job {job_id}, step {i}", str(step["uses"])))
    return refs


def unpinned_reason(uses: str) -> str | None:
    """None, якщо дію зафіксовано за версією; інакше пояснення порушення."""
    uses = uses.strip()
    if uses.startswith("./"):  # локальна дія цього репозиторію
        return None
    if uses.startswith("docker://"):
        image = uses.removeprefix("docker://")
        if "@sha256:" in image:
            return None
        last = image.split("/")[-1]
        tag = last.rsplit(":", 1)[1] if ":" in last else ""
        if not tag or tag == "latest":
            return f"образ {uses} не зафіксовано тегом версії"
        return None
    _, sep, ref = uses.partition("@")
    if not sep or not ref:
        return f"дію {uses} не зафіксовано за версією (потрібно @v4 або SHA коміту)"
    if not PINNED_REF.match(ref):
        return f"дію {uses} прив'язано до рухомого посилання '{ref}', а не до версії"
    return None


def permission_issues(doc: dict) -> list[str]:
    """Права GITHUB_TOKEN: дійсні значення і те, чого вимагають дії з OIDC."""
    issues = []

    def invalid(value) -> bool:
        if value is None or value in ("read-all", "write-all"):
            return False
        return not isinstance(value, dict) or any(
            v not in ("read", "write", "none") for v in value.values()
        )

    if invalid(doc.get("permissions")):
        issues.append(f"Недійсне значення permissions: {doc['permissions']}.")
    jobs = doc.get("jobs")
    for job_id, job in (jobs if isinstance(jobs, dict) else {}).items():
        if not isinstance(job, dict):
            continue
        if invalid(job.get("permissions")):
            issues.append(f"Job {job_id}: недійсне значення permissions: {job['permissions']}.")
            continue
        granted = job.get("permissions", doc.get("permissions"))  # job перекриває workflow
        has_oidc = granted == "write-all" or (
            isinstance(granted, dict) and granted.get("id-token") == "write"
        )
        for step in job.get("steps") or []:
            uses = str(step.get("uses", "")) if isinstance(step, dict) else ""
            aws_role = uses.startswith("aws-actions/configure-aws-credentials@") and (
                "role-to-assume" in (step.get("with") or {})
            )
            pages = uses.startswith("actions/deploy-pages@")
            if (aws_role or pages) and not has_oidc:
                issues.append(f"Job {job_id}: для {uses.split('@')[0]} потрібне id-token: write.")
            if pages and "environment" not in job:
                issues.append(f"Job {job_id}: actions/deploy-pages потребує environment.")
    return issues


def workflow_issues(text: str) -> list[str]:
    """Обов'язкова детермінована перевірка варіанта 15: YAML розбирається;
    є ключі on і jobs; дії зафіксовано за версією."""
    try:
        doc = parse_workflow(text)
    except yaml.YAMLError as exc:
        first = str(exc).splitlines()[0] if str(exc) else type(exc).__name__
        return [f"YAML не розбирається: {first}"]
    if not isinstance(doc, dict):
        return ["Корінь YAML має бути відображенням з ключами on і jobs."]
    issues = []
    if triggers(doc) in (None, "", [], {}):
        issues.append("Немає ключа on (тригери workflow).")
    jobs = doc.get("jobs")
    if not isinstance(jobs, dict) or not jobs:
        issues.append("Немає непорожнього ключа jobs.")
        jobs = {}
    for job_id, job in jobs.items():
        if not isinstance(job, dict):
            issues.append(f"Job {job_id}: опис має бути відображенням.")
        elif "uses" not in job:
            if "runs-on" not in job:
                issues.append(f"Job {job_id}: немає runs-on.")
            if not isinstance(job.get("steps"), list) or not job["steps"]:
                issues.append(f"Job {job_id}: немає steps.")
    for where, uses in action_refs(doc):
        reason = unpinned_reason(uses)
        if reason:
            issues.append(f"{where}: {reason}.")
    issues.extend(permission_issues(doc))
    return issues


def sha_from_memory(text: str) -> list[str]:
    """SHA коміту в чернетці моделі: вона не має доступу до GitHub і пише його з пам'яті.

    Формат такого SHA правильний, але коміту зазвичай не існує, і workflow падає на
    першому кроці. Людина може вставити перевірений SHA у редакторі YAML.
    """
    try:
        doc = parse_workflow(text)
    except yaml.YAMLError:
        return []
    refs = action_refs(doc) if isinstance(doc, dict) else []
    return [
        f"{where}: SHA у {uses.split('@')[0]} не перевірено; вкажи тег релізу, наприклад @v4."
        for where, uses in refs
        if re.search(r"@[0-9a-f]{40}$", uses)
    ]


def workflow_facts(text: str) -> dict:
    """Детерміновані ознаки якості workflow для експерименту і звіту."""
    try:
        doc = parse_workflow(text)
    except yaml.YAMLError:
        doc = None
    if not isinstance(doc, dict):
        return {
            "parses": False,
            "jobs": 0,
            "actions": 0,
            "pinned_actions": 0,
            "explicit_permissions": False,
            "all_jobs_timeout": False,
            "concurrency": False,
            "cache": False,
        }
    jobs = doc.get("jobs")
    if not isinstance(jobs, dict):
        jobs = {}
    job_list = [j for j in jobs.values() if isinstance(j, dict)]
    refs = action_refs(doc)
    text_lower = clean_yaml(text).lower()
    return {
        "parses": True,
        "jobs": len(jobs),
        "actions": len(refs),
        "pinned_actions": sum(unpinned_reason(u) is None for _, u in refs),
        "explicit_permissions": "permissions" in doc
        or (bool(job_list) and all("permissions" in j for j in job_list)),
        "all_jobs_timeout": bool(job_list)
        and all("timeout-minutes" in j or "uses" in j for j in job_list),
        "concurrency": "concurrency" in doc or any("concurrency" in j for j in job_list),
        "cache": "actions/cache@" in text_lower or "cache:" in text_lower,
    }


def intake(ctx: Context, node_input) -> Event:
    """Перевіряє запит користувача і готує стан."""
    text = as_text(node_input).strip()
    ctx.state["drafts"] = 0
    ctx.state["feedback"] = ""
    ctx.state["format_issues"] = []
    ctx.state["check_history"] = []
    if len(text) < MIN_REQUEST_CHARS:
        return Event(
            route="reject",
            output="Опишіть, що має робити workflow, щонайменше одним реченням.",
        )
    if len(text) > MAX_REQUEST_CHARS:
        return Event(
            route="reject",
            output=f"Запит довший за {MAX_REQUEST_CHARS} символів; скоротіть його.",
        )
    ctx.state["request"] = text
    return Event(route="ok", output=text)


def yaml_check(ctx: Context, node_input) -> Event:
    """Guardrail після pipeline_writer: невалідний workflow повертаємо автору
    без витрат на рецензентів."""
    ctx.state["drafts"] = ctx.state.get("drafts", 0) + 1
    draft = node_input if isinstance(node_input, dict) else {}
    text = draft.get("workflow_yaml", "")
    issues = workflow_issues(text) or sha_from_memory(text)
    ctx.state["check_history"] = [*ctx.state.get("check_history", []), len(issues)]
    if issues and ctx.state["drafts"] < MAX_DRAFTS:
        ctx.state["feedback"] = "Виправ порушення детермінованої перевірки: " + " ".join(issues)
        return Event(route="fix", output=issues)
    ctx.state["format_issues"] = issues  # на останній спробі лише фіксуємо
    return Event(route="ok", output=draft)


def gate(ctx: Context, node_input) -> Event:
    """Рішення devops_lead + детерміновані факти + ліміт ітерацій -> маршрут."""
    verdict = node_input if isinstance(node_input, dict) else {}
    issues = ctx.state.get("format_issues") or []
    if verdict.get("decision") == "APPROVE" and not issues:
        ctx.state["stop_reason"] = "approved"
        return Event(route="publish", output=verdict)
    if ctx.state.get("drafts", 0) >= MAX_DRAFTS:
        ctx.state["stop_reason"] = "max_drafts"
        return Event(route="publish", output=verdict)
    ctx.state["feedback"] = "; ".join(verdict.get("comments", []))
    return Event(route="revise", output=verdict)


def render_report(state: dict) -> str:
    """Збирає підсумковий Markdown зі стану сесії."""
    draft = state.get("draft") or {}
    sec = state.get("security_review") or {}
    cost = state.get("cost_review") or {}
    verdict = state.get("verdict") or {}
    facts = workflow_facts(draft.get("workflow_yaml", ""))
    lines = [
        f"# Workflow `{draft.get('file_name', 'ci.yml')}`",
        "",
        f"Запит: {state.get('request', '')}",
        "",
        "## Workflow",
        "```yaml",
        clean_yaml(draft.get("workflow_yaml", "")).rstrip(),
        "```",
        "",
        "## Рішення автора",
        *[f"- {n}" for n in draft.get("design_notes", [])],
        "",
        "## Припущення",
        *[f"- {a}" for a in draft.get("assumptions", [])],
        "",
        "## Детермінована перевірка",
        f"- YAML розбирається: {'так' if facts['parses'] else 'ні'}; jobs: {facts['jobs']}; "
        f"дій зафіксовано: {facts['pinned_actions']} з {facts['actions']}",
        f"- явні permissions: {'так' if facts['explicit_permissions'] else 'ні'}; "
        f"timeout-minutes у всіх jobs: {'так' if facts['all_jobs_timeout'] else 'ні'}; "
        f"concurrency: {'так' if facts['concurrency'] else 'ні'}; "
        f"кеш: {'так' if facts['cache'] else 'ні'}",
        "",
        "## Безпека",
        f"Мінімальні права GITHUB_TOKEN: "
        f"{'так' if sec.get('least_privilege_permissions') else 'ні'}",
        *[
            f"- **{f['severity']}** ({f['category']}): {f['issue']} → {f['recommendation']}"
            for f in sec.get("findings", [])
        ],
        "",
        f"## Вартість (оцінка {cost.get('estimated_minutes_per_run', '?')} хв на запуск)",
        *[
            f"- **{f['impact']}**: {f['issue']} → {f['recommendation']}"
            for f in cost.get("findings", [])
        ],
        "",
        "## Рішення",
        f"{verdict.get('decision', '?')} після {state.get('drafts', 0)} чернеток "
        f"(причина зупинки: {state.get('stop_reason', '?')}).",
    ]
    if verdict.get("decision") != "APPROVE" and verdict.get("comments"):
        lines += [
            "",
            "Невиконані зауваження:",
            *[f"- {c}" for c in verdict["comments"]],
        ]
    if state.get("format_issues"):
        lines += [
            "",
            "Порушення детермінованої перевірки:",
            *[f"- {i}" for i in state["format_issues"]],
        ]
    return "\n".join(lines)


def publish(ctx: Context, node_input) -> Event:
    state = ctx.state.to_dict()
    report = render_report(state)
    ctx.state["report"] = report
    ctx.state["workflow_file"] = clean_yaml((state.get("draft") or {}).get("workflow_yaml", ""))
    return Event(message=report, output=report)


def reject(ctx: Context, node_input) -> Event:
    return Event(message=f"Запит відхилено: {node_input}", output=None)
