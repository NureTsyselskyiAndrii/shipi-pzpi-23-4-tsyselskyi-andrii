import pytest

from kb.vault import iter_notes, parse_note, resolve_note_path, strip_wikilinks
from tests.conftest import FIXTURE_NOTES


def test_properties_tags_and_links(vault):
    note = parse_note(vault, vault / "Процес" / "Definition of Done.md")
    assert note.path == "Процес/Definition of Done.md"
    assert note.title == "Definition of Done"
    assert note.tags == ["процес", "якість", "перевірка"]      # YAML + #тег у тексті
    assert note.aliases == ["DoD", "Критерії готовності"]
    assert note.links == ["Code review", "Semantic Versioning"]
    assert note.properties["source"] == "The Scrum Guide, 2020."
    assert len(note.content_hash) == 64


def test_code_blocks_give_no_tags_or_links(vault):
    note = parse_note(vault, vault / "Архітектура" / "ADR.md")
    assert "notatag" not in note.tags
    assert note.links == ["Semantic Versioning"]


def test_iter_notes_skips_service_folders(vault):
    paths = [n.path for n in iter_notes(vault)]
    assert len(paths) == FIXTURE_NOTES
    assert not any(p.startswith(("_templates", ".obsidian")) for p in paths)


def test_strip_wikilinks():
    text = "див. [[Definition of Done|DoD]] і [[ADR#Статуси]]"
    assert strip_wikilinks(text) == "див. DoD і ADR"


@pytest.mark.parametrize("name", ["Процес/Scrum.md", "Процес/Scrum", "scrum", "[[Scrum#Спринт]]"])
def test_resolve_by_path_or_name(vault, name):
    assert resolve_note_path(vault, name) == (vault / "Процес" / "Scrum.md").resolve()


@pytest.mark.parametrize("name", [
    "../../etc/passwd",            # вихід угору
    "/etc/passwd",                 # абсолютний шлях
    "Процес/../../outside",        # вихід через підкаталог
    ".obsidian/hidden",            # службовий каталог
    "_templates/Нотатка",          # шаблони
])
def test_resolve_rejects_paths_outside_vault(vault, name):
    with pytest.raises(ValueError):
        resolve_note_path(vault, name)


def test_symlink_out_of_vault_is_rejected(vault, tmp_path):
    secret = tmp_path / "secret.md"
    secret.write_text("# Secret\n\nне для індексу\n", encoding="utf-8")
    (vault / "Процес" / "link.md").symlink_to(secret)
    with pytest.raises(ValueError):
        resolve_note_path(vault, "Процес/link.md")
    assert "Процес/link.md" not in [n.path for n in iter_notes(vault)]


def test_missing_note(vault):
    with pytest.raises(FileNotFoundError):
        resolve_note_path(vault, "Неіснуюча нотатка")
