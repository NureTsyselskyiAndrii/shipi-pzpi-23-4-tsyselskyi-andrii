from kb.chunker import chunk_note, split_sections
from kb.vault import Note, parse_note


def test_split_by_headings_keeps_heading_path():
    body = ("# Назва\nВступ.\n\n## Перший\nТекст 1.\n\n### Деталь\nТекст 2.\n\n"
            "## Другий\nТекст 3.\n")
    assert split_sections(body) == [
        ("Назва", "Вступ."),
        ("Назва > Перший", "Текст 1."),
        ("Назва > Перший > Деталь", "Текст 2."),
        ("Назва > Другий", "Текст 3."),
    ]


def test_code_block_comment_is_not_a_heading(vault):
    note = parse_note(vault, vault / "Архітектура" / "ADR.md")
    headings = [h for h, _ in split_sections(note.body)]
    assert headings == ["ADR", "ADR > Структура запису", "ADR > Статуси"]


def test_long_section_is_split_on_paragraphs():
    paragraphs = [f"Абзац {i}. " + "слово " * 40 for i in range(6)]   # ~250 символів
    body = "# Довга\n\n## Розділ\n\n" + "\n\n".join(paragraphs)
    note = Note(path="T/Довга.md", title="Довга", body=body, tags=["тест"])
    chunks = chunk_note(note, max_chars=600)
    assert len(chunks) == 3                                   # по два абзаци
    assert all(len(c.text) <= 600 for c in chunks)
    assert [c.id for c in chunks] == ["T/Довга.md::0", "T/Довга.md::1", "T/Довга.md::2"]
    joined = "\n\n".join(c.text for c in chunks)
    assert all(p.strip() in joined for p in paragraphs)       # жоден абзац не втрачено


def test_embed_text_has_context_without_wikilink_brackets(vault):
    note = parse_note(vault, vault / "Процес" / "Definition of Done.md")
    chunk = chunk_note(note)[1]
    assert chunk.heading == "Definition of Done > DoD нашої команди"
    assert chunk.embed_text.startswith(
        "Нотатка: Definition of Done\nРозділ: Definition of Done > DoD нашої команди\n"
        "Теги: процес, якість, перевірка\n")
    assert "[[" not in chunk.embed_text and "Code review" in chunk.embed_text
    assert "[[Code review]]" in chunk.text                    # текст фрагмента без змін
