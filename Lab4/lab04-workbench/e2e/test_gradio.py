"""Наскрізний тест Gradio: той самий шлях користувача, що й у test_streamlit.py."""

import pytest
from playwright.sync_api import Page, expect
from test_streamlit import NOTE_URL, QUESTION, REQUEST


@pytest.fixture
def app(page: Page, gradio_url: str) -> Page:
    page.goto(gradio_url)
    expect(page.get_by_role("tab")).to_have_count(3)
    return page


def set_yaml(page: Page, text: str) -> None:
    editor = page.locator(".cm-content")
    editor.click()
    editor.press("Control+a")
    page.keyboard.insert_text(text)


def test_question_gets_answer_with_obsidian_link(app: Page):
    box = app.get_by_label("Питання", exact=True)
    box.fill(QUESTION)
    box.press("Enter")
    link = app.get_by_role("link", name="Semantic Versioning#Правила").first
    expect(link).to_have_attribute("href", NOTE_URL)


def test_team_run_check_download_and_save(app: Page):
    app.get_by_role("tab", name="Команда агентів").click()
    app.get_by_label("Опис workflow").fill(REQUEST)
    app.get_by_role("button", name="Запустити команду").click()
    expect(app.get_by_text("YAML пройшов перевірку")).to_be_visible()

    download = app.get_by_role("button", name="Завантажити ci.yml")
    with app.expect_download() as info:
        download.click()
    good = info.value.path().read_text(encoding="utf-8")
    assert info.value.suggested_filename == "ci.yml" and good.startswith("name: CI\non:\n")

    set_yaml(app, good.replace("actions/checkout@v4", "actions/checkout@main"))
    expect(app.get_by_text("YAML не пройшов перевірку")).to_be_visible()
    expect(download).to_be_disabled()
    set_yaml(app, good)
    expect(app.get_by_text("YAML пройшов перевірку")).to_be_visible()

    save = app.get_by_role("button", name="Зберегти в Obsidian (Inbox)")
    app.get_by_label("Ваше ім'я").fill("Тест")
    expect(save).to_be_disabled()
    app.get_by_label("Я перевірив workflow").check()
    expect(save).to_be_enabled()
    save.click()
    expect(app.get_by_text("Збережено: Inbox/Workflow ci")).to_be_visible()
    expect(save).to_be_disabled()
