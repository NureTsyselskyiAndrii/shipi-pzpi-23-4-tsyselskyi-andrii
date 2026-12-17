"""Демонстраційний режим інтерфейсу Gradio без ключа API.

uv run --group gradio python -m tests.demo_gradio [порт]
"""

import sys

from gradio_app import launch
from tests.demo_service import demo_service

if __name__ == "__main__":
    launch(demo_service(), int(sys.argv[1]) if len(sys.argv) > 1 else 7860)
