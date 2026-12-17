"""Перевірка сховища на вимоги ЛР 2 (без API): python -m kb.lint_vault [шлях]

Перевіряє: не менше 15 нотаток у 3-5 папках; властивості tags, source, updated;
не менше двох розділів другого рівня; не менше одного вікі-посилання; посилання
ведуть на наявні нотатки; у графі немає ізольованих нотаток; немає схожих на
секрети рядків. Додатково виводить статистику довжини розділів для вибору chunk_chars.
Зміст нотаток програма не змінює.
"""

import argparse
import re
import statistics
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

from .chunker import split_sections
from .vault import CODE, WIKILINK, iter_notes

H2 = re.compile(r"^##\s+\S", re.M)
SECRET_PATTERNS = {
    "Google API key": re.compile(r"AIza[0-9A-Za-z_\-]{30,}"),
    "private key": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "AWS access key": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "password assignment": re.compile(r"(?i)\b(password|passwd|пароль)\s*[:=]\s*\S+"),
    "secret/token assignment": re.compile(
        r"(?i)\b(secret|token|api[_-]?key)\s*[:=]\s*[\"']?[A-Za-z0-9_\-]{12,}"
    ),
}
# E-mail може бути і службовою адресою (git@github.com), тому лише попередження
EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")


@dataclass
class LintReport:
    notes: int = 0
    folders: dict[str, int] = field(default_factory=dict)
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    section_lengths: list[int] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors


def lint_vault(vault: Path, chunk_chars: int = 1200) -> LintReport:
    report = LintReport()
    notes = list(iter_notes(vault))
    report.notes = len(notes)
    stems = {Path(n.path).stem.lower(): n.path for n in notes}
    paths = {n.path.lower().removesuffix(".md"): n.path for n in notes}
    folders: dict[str, int] = defaultdict(int)
    graph: dict[str, set[str]] = {n.path: set() for n in notes}

    for note in notes:
        folder = note.path.split("/")[0] if "/" in note.path else "(корінь)"
        folders[folder] += 1
        where = note.path
        for prop in ("tags", "source", "updated"):
            value = note.properties.get(prop, "")
            if value in ("", "[]", "None"):
                report.errors.append(f"{where}: властивість '{prop}' порожня або відсутня")
        body = CODE.sub(" ", note.body)
        if len(H2.findall(body)) < 2:
            report.errors.append(f"{where}: менше двох розділів другого рівня (##)")
        links = [m.group(1).strip() for m in WIKILINK.finditer(body)]
        if not links:
            report.errors.append(f"{where}: немає жодного вікі-посилання [[...]]")
        for link in links:
            target = paths.get(link.lower().removesuffix(".md")) or stems.get(
                Path(link).stem.lower()
            )
            if target is None:
                report.warnings.append(f"{where}: посилання [[{link}]] веде на неіснуючу нотатку")
            elif target != note.path:
                graph[note.path].add(target)
                graph[target].add(note.path)
        for name, pattern in SECRET_PATTERNS.items():
            if pattern.search(note.body) or pattern.search(str(note.properties)):
                report.errors.append(f"{where}: схоже на {name}; приберіть із нотатки")
        for email in sorted(set(EMAIL.findall(note.body))):
            report.warnings.append(f"{where}: e-mail '{email}' - чи це не персональні дані?")
        report.section_lengths += [len(text) for _, text in split_sections(note.body)]

    for path, neighbours in graph.items():
        if not neighbours:
            report.errors.append(f"{path}: ізольована нотатка (немає зв'язків з іншими)")
    report.folders = dict(sorted(folders.items()))
    if report.notes < 15:
        report.errors.append(f"нотаток {report.notes}, потрібно не менше 15")
    if not 3 <= len(folders) <= 5:
        report.errors.append(f"папок {len(folders)}, потрібно 3-5")
    long = sum(1 for n in report.section_lengths if n > chunk_chars)
    if long:
        report.warnings.append(
            f"{long} розділ(ів) довші за chunk_chars={chunk_chars}: будуть поділені на абзацах"
        )
    return report


def main() -> None:
    from .config import load_config

    parser = argparse.ArgumentParser(description="Перевірка сховища Obsidian на вимоги ЛР 2")
    parser.add_argument("vault", nargs="?", help="шлях до сховища (типово OBSIDIAN_VAULT)")
    parser.add_argument("--chunk-chars", type=int, default=1200)
    args = parser.parse_args()
    vault = Path(args.vault).resolve() if args.vault else load_config().vault_path

    report = lint_vault(vault, args.chunk_chars)
    print(f"vault: {vault}\nnotes: {report.notes}")
    for folder, count in report.folders.items():
        print(f"  {folder}: {count}")
    if report.section_lengths:
        lengths = sorted(report.section_lengths)
        print(
            f"sections: {len(lengths)}; chars min {lengths[0]}, "
            f"median {statistics.median(lengths):.0f}, max {lengths[-1]}"
        )
    for line in report.errors:
        print(f"ERROR   {line}")
    for line in report.warnings:
        print(f"WARNING {line}")
    print("OK" if report.ok else f"FAILED: {len(report.errors)} error(s)")
    raise SystemExit(0 if report.ok else 1)


if __name__ == "__main__":
    main()
