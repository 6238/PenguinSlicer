"""The Makefile's fast suite: a failing order can be repeated from its log, so the tools' tests
print the seed pytest-randomly chose; and a passing run of the page's tests prints one line, a
failing one everything needed to fix it."""
import shlex
import subprocess
from pathlib import Path

WIZARD = Path(__file__).resolve().parents[2]


def test_the_tools_tests_print_their_random_seed(tmp_path):
    shown = subprocess.run(["make", "--no-print-directory", "-s", "-n", "-C", str(WIZARD), "test-tools"],
                           capture_output=True, text=True, check=True, timeout=30).stdout.strip()
    command = shlex.split(shown)
    assert str(WIZARD / "tests" / "python") in command, shown
    (tmp_path / "test_one.py").write_text("def test_one():\n    pass\n")
    command = [str(tmp_path) if word == str(WIZARD / "tests" / "python") else word for word in command]
    result = subprocess.run(command, capture_output=True, text=True, timeout=60, cwd=WIZARD)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "Using --randomly-seed=" in result.stdout, result.stdout


def _page_tests_on(folder):
    """test-page's own command, run on the test files in `folder`."""
    shown = subprocess.run(["make", "--no-print-directory", "-s", "-n", "-C", str(WIZARD), "test-page"],
                           capture_output=True, text=True, check=True, timeout=30).stdout.strip()
    pattern = str(WIZARD / "tests" / "**" / "*.test.js")
    command = [str(folder / "*.test.js") if word == pattern else word for word in shlex.split(shown)]
    assert command != shlex.split(shown), shown
    return subprocess.run(command, capture_output=True, text=True, timeout=60, cwd=WIZARD)


PASSING = ("import { test } from 'node:test';\n"
           "for (let i = 0; i < 50; i++) test(`passes ${i}`, () => {});\n")
FAILING = ("import { test } from 'node:test';\nimport assert from 'node:assert/strict';\n"
           "test('a sum the page gets wrong', () => { console.log('said along the way'); "
           "assert.deepEqual({ total: 3 }, { total: 4 }); });\n")


def test_a_passing_run_of_the_page_tests_prints_one_line_with_its_seed_count_and_time(tmp_path):
    (tmp_path / "a.test.js").write_text(PASSING)
    result = _page_tests_on(tmp_path)
    assert result.returncode == 0, result.stdout + result.stderr
    [line] = result.stdout.splitlines()
    assert line.startswith("Randomized test order seed: ")
    assert "tests 50," in line and "pass 50," in line and "fail 0," in line and "duration_ms" in line


def test_a_failing_run_of_the_page_tests_prints_the_test_its_place_the_whole_error_and_its_output(tmp_path):
    (tmp_path / "a.test.js").write_text(PASSING)
    (tmp_path / "b.test.js").write_text(FAILING)
    result = _page_tests_on(tmp_path)
    assert result.returncode != 0
    out = result.stdout
    assert "✖ a sum the page gets wrong" in out
    assert f"{tmp_path / 'b.test.js'}:3" in out
    assert "total: 3" in out and "total: 4" in out          # the diff
    assert "said along the way" in out                         # what the failing file wrote
    assert "passes 0" not in out                               # nothing of a passing test
    assert "fail 1," in out
