"""Наскрізні тести Streamlit: те, чого AppTest не бачить, - браузер, файли, посилання."""

import io
import zipfile

import pytest
from playwright.sync_api import Page, expect

QUESTION = "Як нумерувати версії релізів?"
REQUEST = "CI для Python-бібліотеки: pytest на Python 3.12 для кожного push у main."
NOTE_URL = (
    "obsidian://open?vault=se-handbook&file="
    "%D0%A0%D0%B5%D0%BB%D1%96%D0%B7%D0%B8/Semantic%20Versioning.md"
)


@pytest.fixture
def app(page: Page, streamlit_url: str) -> Page:
    page.goto(streamlit_url)
    expect(page.get_by_role("tab")).to_have_count(3)
    return page


def run_team(page: Page) -> None:
    page.get_by_role("tab", name="Команда агентів").click()
    page.get_by_label("Опис workflow").fill(REQUEST)
    page.get_by_role("button", name="Запустити команду").click()
    expect(page.get_by_text("YAML пройшов перевірку")).to_be_visible()


def yaml_area(page: Page):
    return page.get_by_label("Workflow (можна відредагувати")


def edit_yaml(page: Page, text: str) -> None:
    yaml_area(page).fill(text)
    yaml_area(page).press("Control+Enter")


def test_question_gets_answer_with_obsidian_link(app: Page):
    box = app.get_by_test_id("stChatInput").locator("textarea")
    box.fill(QUESTION)
    box.press("Enter")
    answer = app.get_by_test_id("stChatMessage").nth(1)
    expect(answer).to_contain_text("MAJOR.MINOR.PATCH")
    link = answer.get_by_role("link", name="Semantic Versioning#Правила").first
    expect(link).to_have_attribute("href", NOTE_URL)


def test_team_run_downloads_valid_files(app: Page):
    run_team(app)
    with app.expect_download() as info:
        app.get_by_role("button", name="Завантажити ci.yml").click()
    assert info.value.suggested_filename == "ci.yml"
    text = info.value.path().read_text(encoding="utf-8")
    assert text.startswith("name: CI\non:\n") and "actions/checkout@v4" in text

    with app.expect_download() as info:
        app.get_by_role("button", name="Завантажити ZIP").click()
    archive = zipfile.ZipFile(io.BytesIO(info.value.path().read_bytes()))
    assert archive.namelist() == [".github/workflows/ci.yml"]
    assert archive.read(".github/workflows/ci.yml").decode() == text


def test_broken_yaml_blocks_download_until_fixed(app: Page):
    run_team(app)
    good = yaml_area(app).input_value()
    download = app.get_by_role("button", name="Завантажити ci.yml")
    edit_yaml(app, good.replace("actions/checkout@v4", "actions/checkout@main"))
    expect(app.get_by_text("YAML не пройшов перевірку")).to_be_visible()
    expect(download).to_be_disabled()
    edit_yaml(app, good)
    expect(app.get_by_text("YAML пройшов перевірку")).to_be_visible()
    expect(download).to_be_enabled()


def test_saving_needs_name_and_confirmation(app: Page):
    run_team(app)
    save = app.get_by_role("button", name="Зберегти в Obsidian (Inbox)")
    expect(save).to_be_disabled()
    name = app.get_by_label("Ваше ім'я")
    name.fill("Тест")
    name.press("Enter")
    expect(save).to_be_disabled()
    app.get_by_text("Я перевірив workflow").click()
    expect(save).to_be_enabled()
    save.click()
    expect(app.get_by_text("Збережено: Inbox/Workflow ci")).to_be_visible()
    expect(save).to_be_disabled()
    app.get_by_role("tab", name="Історія і метрики").click()
    saved = app.get_by_test_id("stMetric").filter(has_text="Збережено в базу знань")
    expect(saved.get_by_test_id("stMetricValue")).not_to_have_text("0")
