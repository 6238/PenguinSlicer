"""The Claude screen for make -C wizard look-configuration (look_configuration.py says the form):
each row (name, the mockup's picture's name or None, what it shows, reach). The mockup has none."""
from tests_browser.fake_front_server import example


def _opened(w, width, answer):
    server = w.server
    w.set({"claude": True})
    server.script("GET", "/api/claude", *[(200, answer)] * 99)
    server.script("POST", "/api/claude/code", (201, example("wizard-front/claude-code.json")))
    w.open_configuration(".cfg-download")
    if width < 480:
        w.page.click("#cfg-menu-btn")
        w.page.click("#cfg-menu [data-section=claude]")
    else:
        w.page.click("#cfg-nav [data-section=claude]")
    w.page.wait_for_selector(".cfg-claude:not([hidden])")


def none(w, width):
    _opened(w, width, example("wizard-front/claude-none.json"))


def code(w, width):
    none(w, width)
    w.page.click(".cfg-claude > button.cfg-b")
    w.page.wait_for_selector(".cfg-claude-symbols")


def several(w, width):
    _opened(w, width, example("wizard-front/claude.json"))


def asked(w, width):
    several(w, width)
    w.page.click(".cfg-claude [data-act=end]")


SCREENS = [
    ("claude-none", None, "the Claude screen with no Claude connection yet", none),
    ("claude-code", None, "a connection code shown, with its time", code),
    ("claude-connections", None, "two Claude connections, one that ended by itself", several),
    ("claude-end", None, "End asked in the connection's row", asked),
]
