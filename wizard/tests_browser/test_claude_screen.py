"""The Claude screen in Chromium. What it says is held by tests/claude-screen.test.js. Only a browser shows
that Copy copies: the sentence for Claude is selected in a field that is out of sight, and copied
without the permission that the newer way needs inside another site's page."""
from tests_browser.look_configuration_claude import code
from tests_browser.test_parts_step import no_sideways_scroll


def pasted(w):
    """What the clipboard holds, as a field of the page takes it."""
    w.page.evaluate("""() => {
        const field = document.createElement('textarea');
        field.id = 'pasted';
        document.querySelector('.cfg-claude').append(field);
        field.focus();
    }""")
    w.page.keyboard.press("Control+V")
    text = w.page.input_value("#pasted")
    w.page.evaluate("document.querySelector('#pasted').remove()")
    return text


def test_copy_takes_the_address_and_the_sentence_for_claude(wizard):
    w = wizard(320)
    code(w, 320)
    w.page.click(".cfg-claude-line button")
    assert pasted(w) == "https://penguinslicer.popcornpenguins.com/mcp"
    w.page.click(".cfg-claude-given button")
    assert w.page.inner_text(".cfg-claude-given button") == "Copied"
    assert pasted(w) == "connect to PenguinSlicer, code 7K3M-9QXT"
    assert no_sideways_scroll(w.page) == []
