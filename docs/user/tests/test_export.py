"""The export (export.py): the rendered documentation as plain files for a reader who has no
repository (the design's details, "The export and the cold reader"): every page with its links
between the files beside it, the stylesheet and the pictures, the reading order, and the help
texts as plain text, in an empty folder and nothing else.

The real export reads the checkout's rendered pages and writes only under tmp_path; the
refusals use a small tree of their own."""

import hashlib
import json
import re
from pathlib import Path

import pytest

import export
import render

CHECKOUT = Path(__file__).resolve().parents[3]
ORDER = json.loads((CHECKOUT / "docs" / "user" / "order.json").read_text(encoding="utf-8"))
REFERENCE = [page for group in ORDER["reference"] for page in group["pages"]]
LINK = re.compile(r'(?:href|src)="([^"]*)"')


@pytest.fixture(scope="module")
def exported(tmp_path_factory):
    out = tmp_path_factory.mktemp("export") / "documentation"
    export.export(CHECKOUT, out)
    return out


def files_of(folder):
    return sorted(path.relative_to(folder).as_posix() for path in folder.rglob("*")
                  if path.is_file())


def test_it_holds_every_page_the_assets_and_the_two_lists_and_nothing_else(exported):
    pages = ["index", *ORDER["how_to"], *REFERENCE, *ORDER.get("unlinked", [])]
    pictures = sorted(path.name for path in render.pictures_dir(CHECKOUT).glob("*.png"))
    assert files_of(exported) == sorted(
        [f"{page}.html" for page in pages] + ["assets/docs.css"]
        + [f"assets/{name}" for name in pictures] + ["READING-ORDER.txt", "help-texts.txt"])


def test_the_assets_are_the_rendered_files_byte_for_byte(exported):
    assert (exported / "assets" / "docs.css").read_bytes() == \
        (render.assets_dir(CHECKOUT) / "docs.css").read_bytes()
    for path in render.pictures_dir(CHECKOUT).glob("*.png"):
        assert (exported / "assets" / path.name).read_bytes() == path.read_bytes()


def test_every_link_leads_to_a_file_beside_it_or_to_the_open_web(exported):
    for page in exported.glob("*.html"):
        text = page.read_text(encoding="utf-8")
        assert '="/docs' not in text, page.name
        for target in LINK.findall(text):
            if target.startswith("https://"):
                continue
            name, _, anchor = target.partition("#")
            assert not name.startswith("/") and ".." not in name, (page.name, target)
            assert (exported / name).is_file(), (page.name, target)
            if anchor:
                ids = re.findall(r'\bid="([^"]+)"', (exported / name).read_text(encoding="utf-8"))
                assert anchor in ids, (page.name, target)


def test_a_page_differs_from_the_rendered_one_only_in_its_links(exported):
    for page in exported.glob("*.html"):
        rendered = (render.pages_dir(CHECKOUT) / page.name).read_text(encoding="utf-8")
        mine = page.read_text(encoding="utf-8")
        assert LINK.sub("", mine) == LINK.sub("", export.SITE_BAR.sub("", rendered)), page.name


def test_the_reading_order_lists_the_how_to_pages_then_the_reference_pages_in_groups(exported):
    text = (exported / "READING-ORDER.txt").read_text(encoding="utf-8")
    files = re.findall(r"([a-z0-9-]+\.html)", text)
    assert files == ["index.html", *(f"{page}.html" for page in ORDER["how_to"]),
                     *(f"{page}.html" for page in [*REFERENCE, *ORDER.get("unlinked", [])])]
    for group in ORDER["reference"]:
        assert f"\n{group['group']}\n" in text
    assert "1. Getting started" in text and "7. When something goes wrong" in text


def test_the_help_texts_are_plain_text_under_their_help_id_and_screens(exported):
    module = render.help_module_path(CHECKOUT).read_text(encoding="utf-8")
    texts = render.help_texts_of_module(module)
    written = (exported / "help-texts.txt").read_text(encoding="utf-8")
    for help_id, text in texts.items():
        assert f"{help_id} (screens: {' '.join(text['screens'])})\n{text['title']}\n" in written
        assert f"{text['link']['text']} ({text['link']['href']})" in written
    assert "<" not in written and "{" not in written


def test_it_holds_no_source_no_spec_and_no_place_of_the_checkout(exported):
    for path in exported.rglob("*"):
        assert path.suffix in {"", ".html", ".css", ".png", ".txt"}, path
        if path.suffix in {".html", ".css", ".txt"}:
            text = path.read_text(encoding="utf-8")
            assert str(CHECKOUT) not in text and "docs/specs" not in text, path
            # the license agreement has to say where the code and its license are
            assert path.name == "eula.html" or "github.com/6238" not in text, path


def test_a_folder_that_is_not_empty_is_refused_and_nothing_is_written(tmp_path):
    (tmp_path / "notes.txt").write_text("mine")
    with pytest.raises(export.ExportFault, match="is not empty"):
        export.export(CHECKOUT, tmp_path)
    assert files_of(tmp_path) == ["notes.txt"]


def test_an_empty_folder_and_a_new_one_are_taken(tmp_path):
    (tmp_path / "empty").mkdir()
    export.export(CHECKOUT, tmp_path / "empty")
    export.export(CHECKOUT, tmp_path / "new" / "folder")
    assert files_of(tmp_path / "empty") == files_of(tmp_path / "new" / "folder")


def small_tree(root, *, css_named=None, link='<a href="/docs/b#top">b</a>'):
    """A tree of two pages, `index` and `b`, with a stylesheet, as the renderer lays it out."""
    pages = render.pages_dir(root)
    (pages / "assets" / "pictures").mkdir(parents=True)
    css = b"a { }"
    (pages / "assets" / "docs.css").write_bytes(css)
    address = css_named or f"/docs/assets/docs.{hashlib.sha256(css).hexdigest()[:12]}.css"
    head = f'<link rel="stylesheet" href="{address}">'
    (pages / "index.html").write_text(f'{head}<h1 id="c">PenguinSlicer documentation</h1>{link}')
    (pages / "b.html").write_text(f'{head}<h1 id="top">B</h1><a href="/docs">back</a>')
    (pages / "not-found.html").write_text(f'{head}<h1 id="n">Page not found</h1>')
    user = render.user_dir(root)
    user.mkdir(parents=True)
    (user / "order.json").write_text(json.dumps({
        "contents": "index", "not_found": "not-found", "how_to": [],
        "reference": [{"group": "All", "pages": ["b"]}]}))
    module = render.help_module_path(root)
    module.parent.mkdir(parents=True)
    module.write_bytes(render.help_module({}))


def test_the_small_tree_is_exported(tmp_path):
    small_tree(tmp_path / "root")
    export.export(tmp_path / "root", tmp_path / "out")
    assert (tmp_path / "out" / "index.html").read_text() == (
        '<link rel="stylesheet" href="assets/docs.css"><h1 id="c">PenguinSlicer documentation'
        '</h1><a href="b.html#top">b</a>')
    assert '<a href="index.html">back</a>' in (tmp_path / "out" / "b.html").read_text()


@pytest.mark.parametrize("tree, said", [
    ({"css_named": "/docs/assets/docs.000000000000.css"},
     "index.html: /docs/assets/docs.000000000000.css is not docs.css as rendered"),
    ({"css_named": "/docs/assets/nothing.000000000000.css"},
     "index.html: /docs/assets/nothing.000000000000.css names no asset"),
    ({"link": '<a href="/docs/gone">x</a>'}, "index.html: /docs/gone names no page"),
    ({"link": '<a href="/docs/not-found">x</a>'}, "index.html: /docs/not-found names no page"),
    ({"link": '<a href="/elsewhere">x</a>'}, "index.html: /elsewhere is no address of /docs"),
    ({"link": '<a href="http://example.com">x</a>'},
     "index.html: http://example.com is no address of /docs")])
def test_a_page_whose_address_cannot_be_rewritten_is_refused_and_nothing_written(tmp_path, tree,
                                                                                  said):
    small_tree(tmp_path / "root", **tree)
    with pytest.raises(export.ExportFault) as raised:
        export.export(tmp_path / "root", tmp_path / "out")
    assert said in str(raised.value)
    assert not (tmp_path / "out").exists() or files_of(tmp_path / "out") == []


def test_the_command_says_a_refusal_and_exits_1(tmp_path, capsys):
    (tmp_path / "x").write_text("x")
    assert export.main(["--out", str(tmp_path)]) == 1
    assert "is not empty" in capsys.readouterr().err


def test_the_command_without_a_folder_exits_2(capsys):
    assert export.main(["--out", ""]) == 2
    assert "OUT" in capsys.readouterr().err


def test_the_command_writes_the_export(tmp_path, capsys):
    assert export.main(["--out", str(tmp_path / "out")]) == 0
    assert (tmp_path / "out" / "READING-ORDER.txt").is_file()
    assert str(tmp_path / "out") in capsys.readouterr().out
