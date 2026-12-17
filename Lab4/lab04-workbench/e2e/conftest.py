"""Фікстури наскрізних тестів: демонстраційний режим у справжньому браузері, без ключа.

uv run --group e2e playwright install chromium
uv run --group e2e --group gradio pytest e2e

Змінні оточення (необов'язкові):
E2E_CHANNEL=chrome|msedge         встановлений браузер замість Chromium від Playwright
STREAMLIT_URL, GRADIO_URL         уже запущений демонстраційний застосунок
"""

import os
import socket
import subprocess
import sys
import time
import urllib.request
from collections.abc import Iterator
from pathlib import Path

import pytest
from playwright.sync_api import Browser, Page, expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
START_S = 90


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def serve(variable: str, command: list[str]) -> Iterator[str]:
    """Адреса застосунку зі змінної оточення або власний процес на вільному порту."""
    if os.getenv(variable):
        yield os.environ[variable]
        return
    port = free_port()
    url = f"http://localhost:{port}"
    process = subprocess.Popen(
        [sys.executable, *(part.format(port=port) for part in command)],
        cwd=ROOT,
        env={**os.environ, "PYTHONPATH": str(ROOT)},
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        deadline = time.monotonic() + START_S
        while True:
            try:
                urllib.request.urlopen(url, timeout=2)
                break
            except OSError:
                if process.poll() is not None or time.monotonic() > deadline:
                    raise RuntimeError(f"demo application did not start: {command}") from None
                time.sleep(0.3)
        yield url
    finally:
        process.terminate()
        process.wait(timeout=10)


@pytest.fixture(scope="session")
def streamlit_url() -> Iterator[str]:
    yield from serve(
        "STREAMLIT_URL",
        ["-m", "streamlit", "run", "tests/demo_app.py", "--server.port", "{port}"],
    )


@pytest.fixture(scope="session")
def gradio_url() -> Iterator[str]:
    yield from serve("GRADIO_URL", ["-m", "tests.demo_gradio", "{port}"])


@pytest.fixture(scope="session")
def browser() -> Iterator[Browser]:
    with sync_playwright() as p:
        browser = p.chromium.launch(channel=os.getenv("E2E_CHANNEL") or None)
        yield browser
        browser.close()


@pytest.fixture
def page(browser) -> Iterator[Page]:
    expect.set_options(timeout=20_000)
    context = browser.new_context(locale="uk-UA", viewport={"width": 1360, "height": 900})
    page = context.new_page()
    errors: list[str] = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    yield page
    context.close()
    assert not errors, f"помилки JavaScript: {errors}"
