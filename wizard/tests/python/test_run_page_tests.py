"""Node's test runner with no limit of time on a test, and an end to a test that never ends."""

import pytest

from scripts import run_page_tests

NODE = "node"


def run(tmp_path, capfd, body, **limits):
    test = tmp_path / "one.test.js"
    test.write_text(f"require('node:test')('one', async () => {{ {body} }});", encoding="utf-8")
    code = run_page_tests.main([NODE, "--test", str(test)], look_s=0.05, **limits)
    return code, capfd.readouterr().err


def test_the_runners_own_exit_code_is_given(tmp_path, capfd):
    assert run(tmp_path, capfd, "") == (0, "")
    assert run(tmp_path, capfd, "throw new Error('no');")[0] == 1


@pytest.mark.parametrize("held_open", ["", "setInterval(() => {}, 1e6);"])
def test_a_test_waiting_for_what_never_comes_is_ended_and_its_file_named(tmp_path, capfd, held_open):
    code, said = run(tmp_path, capfd, held_open + "await new Promise(() => {});", idle_s=0.5)
    assert code == 1 and "STUCK" in said and "one.test.js" in said


def test_a_test_that_loops_for_ever_is_ended_by_the_processor_time_it_used(tmp_path, capfd):
    code, said = run(tmp_path, capfd, "for (;;);", processor_s=0.5)
    assert code == 1 and "endless loop" in said
