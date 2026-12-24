"""The builders of web addresses, compiled once for a run of the suite.

Werkzeug writes, compiles and runs a small Python function twice for every route of every
application (`Rule._compile_builder`, what `url_for` calls), about half a millisecond each.
A suite that makes a new application for almost every test, as each test's clean start asks,
spent more of its time there than on anything it tests (measured Wed 2026-12-23). The function
is made from the route's text and the names of its parts alone, and is handed the rule at each
call, so two rules of the same text can share one: `install` keeps each by that text. Every
application is still made anew, with its own rules, map and views.

The conftest.py of `front/`, `delivery/` and `slice/` each install it; what it leaves unchanged
is held by `front/tests/test_routes_once.py`.
"""

from werkzeug.routing import rules

#: Werkzeug's own.
REAL = rules.Rule._compile_builder


def install():
    """Share the builders from here on. Called once, by conftest.py, before any application is
    made."""
    kept = {}

    def compile_builder(self, append_unknown=True):
        if self.defaults:          # their values are written into the function: made anew
            return REAL(self, append_unknown)
        key = (self.rule, tuple(self._trace), append_unknown)
        if key not in kept:
            kept[key] = REAL(self, append_unknown)
        return kept[key]

    rules.Rule._compile_builder = compile_builder
