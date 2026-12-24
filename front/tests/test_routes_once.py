"""test_support/routes_once.py shares the builders of web addresses between the applications of
a run: every address is still the one Werkzeug builds, and no rule answers for another."""

import pytest
import routes_once
from flask import Flask
from werkzeug.routing import BaseConverter, rules


class Shouted(BaseConverter):
    def to_url(self, value):
        return super().to_url(value.upper())


def application(shouts=False):
    app = Flask("made")
    if shouts:
        app.url_map.converters["string"] = app.url_map.converters["default"] = Shouted
    app.add_url_rule("/parts/<part>", "part", lambda part: part)
    app.add_url_rule("/plates/<int:part>", "plate", lambda part: str(part))
    app.add_url_rule("/first", "page", str, defaults={"n": 1})
    app.add_url_rule("/page/<int:n>", "page", str)
    return app


def addresses(app):
    with app.test_request_context():
        return [app.url_for("part", part="a b/c", more="x&y"), app.url_for("part", part="d"),
                app.url_for("plate", part=7), app.url_for("page", n=1), app.url_for("page", n=2)]


@pytest.mark.parametrize("shouts", [False, True])
def test_every_address_is_the_one_werkzeug_builds(monkeypatch, shouts):
    shared = [addresses(application(shouts)) for _ in range(2)]
    monkeypatch.setattr(rules.Rule, "_compile_builder", routes_once.REAL)
    assert shared == [addresses(application(shouts))] * 2


def test_the_builders_are_compiled_once_for_every_application():
    first, second = application(), application()
    built = [[rule._build for rule in app.url_map.iter_rules() if not rule.defaults]
             for app in (first, second)]
    assert [b.__func__ for b in built[0]] == [b.__func__ for b in built[1]]
