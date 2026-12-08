"""Знімки для TESTING.md: вивід `pytest -v` і HTML-звіт покриття (pytest-cov).

Запуск з кореня проєкту:  python scripts/make_test_screenshots.py
Скрипт сам запускає pytest, тому на знімку завжди актуальний результат.
"""
import html
import os
import subprocess
import sys

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tests', 'e2e'))

from live_server import launch_browser  # noqa: E402

OUT = os.path.join(ROOT, 'docs', 'screenshots')
WIDTH = 1180

TERMINAL_PAGE = """<!doctype html><meta charset="utf-8">
<style>
  body {{ margin: 0; background: #0f1419; }}
  .bar {{ background: #1f2630; color: #9aa5b1; font: 13px Segoe UI, sans-serif; padding: 8px 14px; }}
  pre {{ margin: 0; padding: 14px 18px; color: #d6dde6; font: 13px/1.45 Consolas, monospace; white-space: pre-wrap; }}
  .ok {{ color: #7ee787; }} .bad {{ color: #ff7b72; }} .head {{ color: #79c0ff; }}
</style>
<div class="bar">PS D:\\lab07-testing&gt; {command}</div>
<pre>{output}</pre>"""


def run(args):
    """Запускає pytest у поточному інтерпретаторі; повертає вивід (stdout+stderr)."""
    result = subprocess.run([sys.executable, '-m', 'pytest', *args], cwd=ROOT,
                            capture_output=True, text=True, encoding='utf-8',
                            env={**os.environ, 'PYTHONIOENCODING': 'utf-8'})
    return result.stdout + result.stderr


def colorize(text):
    """Підсвічує PASSED/FAILED і заголовки так, як це робить термінал."""
    lines = []
    for line in html.escape(text).splitlines():
        if line.startswith('=') or line.startswith('_'):
            line = f'<span class="head">{line}</span>'
        line = line.replace('PASSED', '<span class="ok">PASSED</span>')
        line = line.replace('FAILED', '<span class="bad">FAILED</span>')
        lines.append(line)
    return '\n'.join(lines)


def shot_terminal(page, command, args, name):
    output = run(args)
    page.set_content(TERMINAL_PAGE.format(command=html.escape(command), output=colorize(output)))
    page.screenshot(path=os.path.join(OUT, name), full_page=True)
    print('✓', name)


def main():
    os.makedirs(OUT, exist_ok=True)
    with sync_playwright() as p:
        browser = launch_browser(p)
        page = browser.new_page(viewport={'width': WIDTH, 'height': 700})

        shot_terminal(page, 'pytest -v', ['-v', '-p', 'no:cacheprovider'], 'pytest-v.png')
        shot_terminal(page, 'pytest -m e2e -v', ['-m', 'e2e', '-v', '-p', 'no:cacheprovider'], 'pytest-e2e.png')
        shot_terminal(page, 'pytest --cov --cov-report=term-missing --cov-report=html',
                      ['--cov', '--cov-report=term-missing', '--cov-report=html', '-q', '-p', 'no:cacheprovider'],
                      'coverage-terminal.png')

        page.set_viewport_size({'width': 880, 'height': 450})  # лише таблиця, без порожнього поля
        page.goto('file:///' + os.path.join(ROOT, 'htmlcov', 'index.html').replace('\\', '/'))
        page.screenshot(path=os.path.join(OUT, 'coverage-html.png'), full_page=True)
        print('✓ coverage-html.png')
        browser.close()


if __name__ == '__main__':
    main()
