"""The renderer (render.py): each construct of the page dialect and the help text dialect, each
refusal, the anchors plugin's ids, the recorded inputs, the asset addresses by hash, docs.css from
panel.css, the help texts' module, published.json only growing, and the render check.

Every test renders a small tree of its own under tmp_path, laid out as the repository is, so
nothing here reads or writes the checkout."""

import hashlib
import json
import re
from pathlib import Path

import pytest

import render

PANEL_CSS = """/* the panel */
#wizard {
  --bg: #f6f8fa; --panel: #ffffff; --ink: #1f2328;
  --accent: #2f81f7; --line: #d0d7de;
  position: absolute;
  font: 14px/1.45 -apple-system, "Segoe UI", sans-serif;
}
#other { --bg: #000000; }
"""

TABLE = {
    "format": 2,
    "orca_version": "2.4.2",
    "settings": [
        {"name": "layer_height", "kind": "number", "label": "Layer height", "section": "Quality",
         "group": "Layer height", "explanation": "Slicing height for each layer | more <b>time</b>.",
         "unit": "mm", "per_variant": False, "number_form": "decimal", "min": 0,
         "follows_nozzle": True, "default": "0.2"},
        {"name": "wall_loops", "kind": "number", "label": "Wall loops", "section": "Strength",
         "group": "Walls", "explanation": "Number of walls.", "per_variant": False,
         "number_form": "integer", "min": 0, "max": 1000, "default": "2"},
    ],
    "filament_settings": [
        {"name": "filament_soluble", "kind": "choice", "label": "Soluble material",
         "section": "Filament", "group": "Basic information", "explanation": "Soluble.",
         "per_variant": True, "choices": [{"value": "0", "label": "Off"},
                                          {"value": "1", "label": "On"}], "default": "0"},
    ],
}

HOWTO_A = """# First thing

Some text with a [link to the reference](ref.md#the-h2-family-the-bambu-lab-h2s) and
[the second](b.md) and [the contents](index.md) and [outside](https://example.org/x).

![The Parts step](picture:shot)

## A section

| A | B |
|---|---|
| 1 | 2 |

```
a code block
```
"""

HOWTO_B = """# Second thing

Back to [the first](a.md#a-section).
"""

REF = """# A reference

## The H2 family: the Bambu Lab H2S

<!-- covers: codes slice.too_many_parts front.part_too_large -->

Text.

## The H2 family: the Bambu Lab H2S

Again.
"""

INDEX = """# PenguinSlicer documentation

- [First](a.md)
"""

NOT_FOUND = """# There is no page here

[Contents](index.md)
"""

HELP = """---
screens: step:parts config:printers/list
---
# The Parts step

Add the parts you want to print. Press **Remove all parts** to start again.

- Click a part in Onshape.
- Drop an STL file on the **upload area**.

[Read more: A reference](ref.md#the-h2-family-the-bambu-lab-h2s)
"""


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(text, bytes):
        path.write_bytes(text)
    else:
        path.write_text(text, encoding="utf-8")


LANDING = """<link rel="stylesheet" href="{landing.css}">
{site-bar}
<img src="picture:shot" alt="A part">
"""


def make_tree(root, pages=None, helps=None, published=(), redirects=None, pictures=None,
              docs_links=None):
    user = root / "docs" / "user"
    order = {"contents": "index", "not_found": "not-found", "how_to": ["a", "b"],
             "reference": [{"group": "Things", "pages": ["ref"]}], "glossary": "ref",
             "glossary_terms": [], "enforced_terms": []}
    write(user / "order.json", json.dumps(order))
    write(user / "redirects.json", json.dumps(redirects or {"guides": [], "docs": []}))
    write(user / "published.json", json.dumps({"about": "x", "addresses": list(published)}))
    pics = pictures if pictures is not None else [{"name": "shot", "shows": "s", "width": 480,
                                                   "pages": ["a"], "reach": ""}]
    write(user / "pictures.json", json.dumps({"about": "x", "pictures": pics}))
    sources = {"index": INDEX, "not-found": NOT_FOUND, "a": HOWTO_A, "b": HOWTO_B, "ref": REF}
    sources.update(pages or {})
    for page, text in sources.items():
        if text is not None:
            write(user / "pages" / f"{page}.md", text)
    for help_id, text in (helps if helps is not None else {"step-parts": HELP}).items():
        write(user / "help" / f"{help_id}.md", text)
    write(root / "wizard" / "src" / "css" / "panel.css", PANEL_CSS)
    write(root / "wizard" / "src" / "css" / "type.css",
          (render.ROOT / "wizard" / "src" / "css" / "type.css").read_text(encoding="utf-8"))
    for name in ("css/site-bar.css", "index.html"):
        write(root / "wizard" / "src" / name,
              (render.ROOT / "wizard" / "src" / name).read_text(encoding="utf-8"))
    write(user / "landing" / "landing.css", "h1 { margin: 0; }\n")
    write(user / "landing" / "landing.html", LANDING)
    write(root / "slice" / "src" / "penguin_slice" / "settings" / "table.json", json.dumps(TABLE))
    write(render.pictures_dir(root) / "shot.png", render.grey_png(960, 600))
    if docs_links is not None:
        write(root / "wizard" / "src" / "docs-links.js", docs_links)
    return root


def rendered(root, page):
    return render.render(root).outputs[render.pages_dir(root) / f"{page}.html"].decode("utf-8")


def faults_of(root):
    with pytest.raises(render.RenderFaults) as caught:
        render.render(root)
    return caught.value.faults


# ---- the page dialect ----------------------------------------------------------------------

def test_headings_take_the_anchors_plugins_ids_made_unique(tmp_path):
    html = rendered(make_tree(tmp_path), "ref")
    assert '<h2 id="the-h2-family-the-bambu-lab-h2s">' in html
    assert '<h2 id="the-h2-family-the-bambu-lab-h2s-1">' in html


def test_links_to_pages_become_docs_addresses_and_https_stays(tmp_path):
    html = rendered(make_tree(tmp_path), "a")
    assert 'href="/docs/ref#the-h2-family-the-bambu-lab-h2s"' in html
    assert 'href="/docs/b"' in html
    assert 'href="/docs"' in html
    assert 'href="https://example.org/x"' in html


def test_a_picture_is_an_img_at_its_hashed_address_with_its_size(tmp_path):
    root = make_tree(tmp_path)
    html = rendered(root, "a")
    digest = hashlib.sha256((render.pictures_dir(root) / "shot.png").read_bytes()).hexdigest()
    assert (f'<img src="/docs/assets/shot.{digest[:12]}.png" alt="The Parts step" '
            'width="480" height="300">') in html


def test_tables_and_code_blocks_render(tmp_path):
    html = rendered(make_tree(tmp_path), "a")
    assert '<div class="table-wrap">\n<table>\n<colgroup><col><col></colgroup>' in html
    assert '<td class="cell-short">2</td>' in html and "</table>\n</div>" in html
    assert "<pre><code>a code block\n</code></pre>" in html


def test_a_how_to_page_carries_its_number_its_first_line_and_its_next(tmp_path):
    root = make_tree(tmp_path)
    first, second = rendered(root, "a"), rendered(root, "b")
    head = '<a class="site-bar-link" href="/docs" aria-current="page">Docs</a>'
    assert head in first and head in second
    assert '<p class="docs-crumb">How-to · page 1 of 2</p>' in first
    assert '<h1 id="first-thing">1. First thing</h1>' in first
    assert "<title>1. First thing · PenguinSlicer documentation</title>" in first
    assert ('<p class="docs-next"><span>Next</span><a href="/docs/b">2. Second thing</a></p>'
            in first)
    assert "Previous" not in first and "docs-next" not in second
    assert ('<p class="docs-nav"><span>Previous</span><a href="/docs/a">1. First thing</a></p>'
            in second)


def test_the_landing_page_has_the_bar_its_style_and_its_pictures_at_their_addresses(tmp_path):
    root = make_tree(tmp_path)
    outputs = render.render(root).outputs
    html = outputs[render.landing_path(root)].decode("utf-8")
    css = outputs[render.assets_dir(root) / "landing.css"]
    assert f'href="{render.asset_address("landing.css", css)}"' in html
    assert css.endswith(b"h1 { margin: 0; }\n") and b"--text-lead" in css and b".site-bar" in css
    assert re.search(r'<img src="/docs/assets/shot\.[0-9a-f]{12}\.png" width="480" height="300"', html)
    # the app's bar, with this page marked in place of the app, shown, each link in the same tab
    bar = html[html.index("<nav"):html.index("</nav>")]
    assert '<a class="site-bar-home" href="/" aria-current="page">' in bar
    assert bar.count("aria-current") == 1 and "hidden>" not in bar and "_blank" not in bar
    write(root / "docs" / "user" / "landing" / "landing.html", '<img src="picture:gone">')
    with pytest.raises(render.RenderFaults, match="no picture gone"):
        render.render(root)


def test_cloudflare_is_told_to_leave_the_addresses_in_every_page(tmp_path):
    root = make_tree(tmp_path)
    write(root / "docs" / "user" / "landing" / "landing.html", "<body>\n<p>a@example.com</p>\n</body>")
    landing = render.render(root).outputs[render.landing_path(root)].decode("utf-8")
    for html in (landing, rendered(root, "ref")):
        assert re.search(r"<body><!--email_off-->.*<!--/email_off--></body>", html, re.S)


def test_a_reference_page_has_no_number_and_no_next(tmp_path):
    html = rendered(make_tree(tmp_path), "ref")
    assert '<h1 id="a-reference">A reference</h1>' in html
    assert "docs-next" not in html and "Previous" not in html
    assert '<p class="docs-crumb">Reference · Things</p>' in html


def test_every_page_carries_the_navigation_with_its_own_page_marked(tmp_path):
    root = make_tree(tmp_path)
    for page in ("index", "not-found", "a", "b", "ref"):
        html = rendered(root, page)
        nav = html[html.index('<nav class="site-nav"'):]
        nav = nav[:nav.index("</nav>")]
        assert '<p class="nav-label">How-to</p>' in nav and '<p class="nav-label">Reference</p>' in nav
        assert '<p class="nav-group">Things</p>' in nav
        links = re.findall(r'<li class="docs-nav"><a href="/docs/([a-z-]+)"( aria-current="page")?>'
                           r"([^<]+)</a></li>", nav)
        assert [(target, text) for target, _c, text in links] == [
            ("a", "1. First thing"), ("b", "2. Second thing"), ("ref", "A reference")]
        assert [target for target, current, _t in links if current] == \
            ([page] if page in ("a", "b", "ref") else [])
        # before the page in the source; a narrow window's style puts it under the page
        assert html.index('<nav class="site-nav"') < html.index("<main")
        assert f'href="{"/docs" if page in ("index", "not-found") else "/docs/" + page}#all-pages"' in html


def test_the_navigation_takes_a_short_label_from_the_order_file(tmp_path):
    root = make_tree(tmp_path)
    path = root / "docs" / "user" / "order.json"
    order = json.loads(path.read_text(encoding="utf-8"))
    order["nav_titles"] = {"ref": "Short"}
    write(path, json.dumps(order))
    html = rendered(root, "a")
    assert '<a href="/docs/ref">Short</a>' in html
    assert "<title>A reference · PenguinSlicer documentation</title>" in rendered(root, "ref")


def test_a_page_with_two_sections_lists_them_and_a_page_with_fewer_does_not(tmp_path):
    page = "# A reference\n\n## The H2 family: the Bambu Lab H2S\n\nText.\n\n## After `x`\n\n### Deeper\n"
    root = make_tree(tmp_path, pages={"ref": page})
    html = rendered(root, "ref")
    toc = html[html.index('<nav class="page-toc"'):]
    assert re.findall(r'<li class="docs-nav"><a href="([^"]+)">([^<]+)</a></li>', toc) == [
        ("/docs/ref#the-h2-family-the-bambu-lab-h2s", "The H2 family: the Bambu Lab H2S"),
        ("/docs/ref#after-x", "After x")]
    assert "page-toc" not in rendered(root, "a") and "page-toc" not in rendered(root, "index")


def test_a_table_lays_its_columns_by_what_they_hold(tmp_path):
    long_a, long_b = "word " * 30, "word " * 120
    page = (HOWTO_A + f"\n| Name | What it does | Why |\n|---|---|---|\n| Short one | {long_a}| {long_b}|\n"
            f"| Other | {long_a}| {long_b}|\n")
    html = rendered(make_tree(tmp_path, pages={"a": page}), "a")
    # the short column takes what it needs on one line; the others share by the root of their length
    assert '<colgroup><col><col class="w30"><col class="w60"></colgroup>' in html
    assert '<th class="cell-short">Name</th>' in html and '<td class="cell-short">Short one</td>' in html
    assert '<th class="cell-text">Why</th>' in html and html.count('<td class="cell-text">') == 4
    css = render.render(make_tree(tmp_path / "x")).outputs[
        render.assets_dir(tmp_path / "x") / "docs.css"].decode("utf-8")
    assert "col.w30 { width: 30%; }" in css and "col.w60 { width: 60%; }" in css


def test_a_column_of_names_and_phrases_wraps_but_is_no_column_of_sentences(tmp_path):
    names = ["A setting's rather long name here", "Other"]
    page = HOWTO_A + "\n| Setting | Why it matters to the reader |\n|---|---|\n" + "".join(
        f"| {name} | {'word ' * 40}|\n" for name in names)
    html = rendered(make_tree(tmp_path, pages={"a": page}), "a")
    assert '<th class="cell-mid">Setting</th>' in html and '<td class="cell-mid">Other</td>' in html
    # a header longer than a short value's makes its column one that may wrap
    assert '<th class="cell-text">Why it matters to the reader</th>' in html


@pytest.mark.parametrize("labels, fault", [
    ({"nowhere": "X"}, "docs/user/order.json:1: nav_titles names nowhere, which is no page"),
    ({"ref": "  "}, "docs/user/order.json:1: the nav_titles label of ref is empty"),
    (["ref"], "docs/user/order.json:1: nav_titles is an object of page id to label"),
])
def test_a_navigation_label_for_no_page_or_of_nothing_is_refused(tmp_path, labels, fault):
    root = make_tree(tmp_path)
    path = root / "docs" / "user" / "order.json"
    order = json.loads(path.read_text(encoding="utf-8"))
    order["nav_titles"] = labels
    write(path, json.dumps(order))
    assert faults_of(root) == [fault]


def test_a_code_span_holding_a_quoted_sentence_is_set_as_a_quote(tmp_path):
    page = HOWTO_A + '\nIt says `"Bracket: this part is flat."` and you type `uv run x --name "A b"`.\n'
    html = rendered(make_tree(tmp_path, pages={"a": page}), "a")
    assert "It says &quot;Bracket: this part is flat.&quot; and you type" in html
    assert "<code>uv run x --name &quot;A b&quot;</code>" in html


def test_the_contents_page_is_titled_alone(tmp_path):
    assert "<title>PenguinSlicer documentation</title>" in rendered(make_tree(tmp_path), "index")


def test_a_coverage_mark_and_a_figure_stay_as_comments(tmp_path):
    root = make_tree(tmp_path, pages={"ref": REF + "\n| Limit | Figure |\n|---|---|\n"
                                      "| Parts | 150 <!-- figure: max_instances --> |\n"})
    html = rendered(root, "ref")
    assert "<!-- covers: codes slice.too_many_parts front.part_too_large -->" in html
    assert "150 <!-- figure: max_instances -->" in html


def test_a_page_runs_no_script_and_links_only_its_stylesheet(tmp_path):
    root = make_tree(tmp_path)
    html = rendered(root, "a")
    css = render.render(root).outputs[render.assets_dir(root) / "docs.css"]
    digest = hashlib.sha256(css).hexdigest()[:12]
    assert f'<link rel="stylesheet" href="/docs/assets/docs.{digest}.css">' in html
    assert "<script" not in html and "style=" not in html


# ---- the settings table ----------------------------------------------------------------------

def test_the_generated_part_is_a_table_for_each_section_and_group(tmp_path):
    page = ("# A reference\n\n## The H2 family: the Bambu Lab H2S\n\n## Every setting\n\n"
            "<!-- generated: settings-table -->\n\n## After\n")
    html = rendered(make_tree(tmp_path, pages={"ref": page}), "ref")
    assert '<h3 id="quality-layer-height">Quality: Layer height</h3>' in html
    assert '<h3 id="strength-walls">Strength: Walls</h3>' in html
    assert '<h3 id="filament-basic-information">Filament: Basic information</h3>' in html
    assert ">Layer height</td>" in html and ">Follows the nozzle</td>" in html
    assert ">0 or more</td>" in html
    assert ">0 to 1000, whole numbers</td>" in html
    assert ">Off, On</td>" in html and ">Set per flow</td>" in html
    # Orca's words, marked as such, are text: a pipe or a tag in them is drawn as it is.
    assert ">Orca Slicer: Slicing height for each layer | more &lt;b&gt;time&lt;/b&gt;.</td>" in html
    assert '<h2 id="after">After</h2>' in html


# ---- refusals ----------------------------------------------------------------------------------

@pytest.mark.parametrize("line, rule", [
    ("[x](nowhere.md)", "no documentation page nowhere"),
    ("[x](b.md#no-such-anchor)", "b has no anchor no-such-anchor"),
    ("[x](http://example.org)", "a link is to another page (<page>.md#<anchor>) or https://"),
    ("[x](picture.png)", "a link is to another page (<page>.md#<anchor>) or https://"),
    ("[x](#a-section)", "a link is to another page (<page>.md#<anchor>) or https://"),
    ("[x](javascript:alert(1))", "a link is to another page (<page>.md#<anchor>) or https://"),
    ("[x](not-found.md)", "no documentation page not-found"),
    ("![x](picture:unlisted)", "the picture unlisted is not in pictures.json"),
    ("![x](shot.png)", "a picture is ![<what it shows>](picture:<name>)"),
    ("<div>html</div>", "HTML is not part of the dialect"),
    ("A <b>tag</b> inline.", "HTML is not part of the dialect"),
    ("#### Too deep", "no heading deeper than ###"),
    ("# A second title", "the title is the only # heading, and the first line"),
    ("<!-- generated: something-else -->", "HTML is not part of the dialect"),
    ("<!-- covers: colours red -->", "a coverage mark's kind is one of"),
    ("<!-- covers: service-codes slice.x -->", "service-codes takes no names"),
    ("```mermaid\nflowchart TB\n```", "no diagram: the pages run no script"),
])
def test_each_construct_outside_the_dialect_is_refused_naming_its_line(tmp_path, line, rule):
    root = make_tree(tmp_path, pages={"b": HOWTO_B + "\nOne line.\n\n" + line + "\n"})
    faults = faults_of(root)
    assert len(faults) == 1, faults
    assert faults[0].startswith("docs/user/pages/b.md:7: ")
    assert rule in faults[0]


def test_a_page_without_its_title_first_is_refused(tmp_path):
    faults = faults_of(make_tree(tmp_path, pages={"b": "Text first.\n\n# Title\n"}))
    assert faults == ["docs/user/pages/b.md:1: the title is the only # heading, and the first line"]


def test_a_picture_not_taken_is_refused(tmp_path):
    root = make_tree(tmp_path)
    (render.pictures_dir(root) / "shot.png").unlink()
    assert faults_of(root) == ["docs/user/pages/a.md:6: the picture shot is not taken: no "
                               "front/src/penguin_front/docs_pages/assets/pictures/shot.png"]


def test_an_anchor_a_redirect_keeps_that_the_page_lacks_is_refused(tmp_path):
    redirects = {"guides": [{"from": "/guides/old", "to": "/docs/ref",
                             "anchors": ["the-h2-family-the-bambu-lab-h2s", "gone"]}], "docs": []}
    assert faults_of(make_tree(tmp_path, redirects=redirects)) == [
        "docs/user/redirects.json:1: /guides/old: ref has no anchor gone"]


def test_every_fault_of_a_run_is_reported_at_once(tmp_path):
    root = make_tree(tmp_path, pages={"a": HOWTO_A + "\n#### deep\n", "b": HOWTO_B + "\n<i>x</i>\n"})
    assert len(faults_of(root)) == 2


# ---- the help text dialect -------------------------------------------------------------------

def test_a_help_text_becomes_runs_of_text_and_bold_with_its_link(tmp_path):
    root = make_tree(tmp_path)
    module = render.render(root).outputs[render.help_module_path(root)].decode("utf-8")
    texts = render.help_texts_of_module(module)
    assert texts["step-parts"] == {
        "title": "The Parts step",
        "screens": ["step:parts", "config:printers/list"],
        "blocks": [
            {"p": [{"text": "Add the parts you want to print. Press "}, {"bold": "Remove all parts"},
                   {"text": " to start again."}]},
            {"ul": [[{"text": "Click a part in Onshape."}],
                    [{"text": "Drop an STL file on the "}, {"bold": "upload area"}, {"text": "."}]]},
        ],
        "link": {"text": "Read more: A reference", "href": "/docs/ref#the-h2-family-the-bambu-lab-h2s"},
        "source": hashlib.sha256(HELP.encode("utf-8")).hexdigest(),
    }
    assert module.startswith("// Made by docs/user/render.py")
    assert "export const SCREEN_HELP_TEXTS = Object.freeze(" in module


def test_a_help_texts_runs_carry_no_markup(tmp_path):
    text = HELP.replace("Add the parts", "Add &lt;b&gt; the parts")
    root = make_tree(tmp_path, helps={"step-parts": text})
    module = render.render(root).outputs[render.help_module_path(root)].decode("utf-8")
    first = render.help_texts_of_module(module)["step-parts"]["blocks"][0]["p"][0]
    assert first == {"text": "Add <b> the parts you want to print. Press "}


def help_text(body, screens="step:parts", link="[Read more: A reference](ref.md)"):
    return f"---\nscreens: {screens}\n---\n# The Parts step\n\n{body}\n\n{link}\n"


@pytest.mark.parametrize("text, rule", [
    (help_text(" ".join(["word"] * 141)), "the body has 141 words; at most 140"),
    (help_text("One.\n\nTwo.\n\nThree.\n\nFour.\n\nFive."), "the body has 5 blocks; at most 4"),
    (help_text("- a\n\nText.\n\n- b"), "at most one bullet list"),
    (help_text("See ![x](picture:shot)."), "a help text holds no picture"),
    (help_text("See [here](ref.md)."), "the only link is the last line"),
    (help_text("## Heading"), "a help text has no heading but its title"),
    (help_text("| a |\n|---|\n| 1 |"), "a help text holds no table"),
    (help_text("A <b>tag</b>."), "a help text holds no HTML"),
    (help_text("An *emphasis*."), "a help text holds only text and **bold**"),
    (help_text("Text.", link="[Read more: Wrong](ref.md)"), "the link's words are \"Read more: A reference\""),
    (help_text("Text.", link="[Read more: Gone](gone.md)"), "no documentation page gone"),
    (help_text("Text.", link="[Read more: A reference](http://x)"), "the last line is [Read more: <page title>](<page>.md#<anchor>)"),
    (help_text("Text.", link="Plain text."), "the last line is [Read more: <page title>](<page>.md#<anchor>)"),
    (help_text("Text.", screens="nowhere"), "a screen key is step:<step>, advanced or config:<section>/<screen>"),
    ("# The Parts step\n\nText.\n\n[Read more: A reference](ref.md)\n", "a help text starts with front matter holding screens"),
    (help_text("Text.").replace("# The Parts step", "# " + "T" * 41), "the title has 41 characters; at most 40"),
])
def test_each_help_text_outside_its_dialect_or_budget_is_refused(tmp_path, text, rule):
    faults = faults_of(make_tree(tmp_path, helps={"step-parts": text}))
    assert len(faults) == 1, faults
    assert faults[0].startswith("docs/user/help/step-parts.md:")
    assert rule in faults[0]


# ---- recorded inputs and assets -----------------------------------------------------------------

def test_each_page_records_the_hash_of_its_inputs(tmp_path):
    root = make_tree(tmp_path)
    write_all(root)
    html = (render.pages_dir(root) / "a.html").read_text(encoding="utf-8")
    recorded = re.search(r'<meta name="penguin-docs-inputs" content="([0-9a-f]{64})">', html).group(1)
    assert recorded == render.recorded_inputs(root, "a")
    # A picture's new bytes change the inputs of the page that shows it, and of no other.
    before_b = render.recorded_inputs(root, "b")
    write(render.pictures_dir(root) / "shot.png", render.grey_png(960, 602))
    assert render.recorded_inputs(root, "a") != recorded
    assert render.recorded_inputs(root, "b") == before_b


def test_the_settings_table_is_an_input_of_the_page_that_generates_from_it(tmp_path):
    page = "# A reference\n\n## The H2 family: the Bambu Lab H2S\n\n<!-- generated: settings-table -->\n"
    root = make_tree(tmp_path, pages={"ref": page})
    write_all(root)
    before, before_a = render.recorded_inputs(root, "ref"), render.recorded_inputs(root, "a")
    table = render.settings_table_path(root)
    write(table, table.read_text(encoding="utf-8").replace("Wall loops", "Walls"))
    assert render.recorded_inputs(root, "ref") != before
    assert render.recorded_inputs(root, "a") == before_a


def test_every_pages_title_is_an_input_of_every_page_since_the_navigation_shows_it(tmp_path):
    root = make_tree(tmp_path)
    write_all(root)
    before = {page: render.recorded_inputs(root, page) for page in ("a", "ref", "index")}
    write(root / "docs" / "user" / "pages" / "b.md", HOWTO_B.replace("Second thing", "Other"))
    assert all(render.recorded_inputs(root, page) != was for page, was in before.items())
    # and a page's text, not its title, is no input of another page
    before = render.recorded_inputs(root, "a")
    write(root / "docs" / "user" / "pages" / "b.md", "# Other\n\nNew words, to [the first](a.md).\n")
    assert render.recorded_inputs(root, "a") == before


def test_docs_css_takes_the_panels_colours_and_the_type_scale(tmp_path):
    root = make_tree(tmp_path)
    css = render.render(root).outputs[render.assets_dir(root) / "docs.css"].decode("utf-8")
    assert "--bg: #f6f8fa;" in css and "--accent: #2f81f7;" in css and "--line: #d0d7de;" in css
    assert "#000000" not in css
    assert "--text-lead: 16px;" in css and "--weight-strong: 600;" in css and "--font-sans:" in css
    assert "vw" not in css


def test_docs_css_names_type_only_through_the_type_scale():
    """The site's own rules write no size, line height, weight or letter spacing of their own:
    each is a name of the type scale (or the code span's size relative to its text)."""
    for line in render.CSS_BODY.splitlines():
        for name, value in re.findall(r"(font-size|line-height|font-weight|letter-spacing|font-family|font)"
                                      r":\s*([^;}]+)", line):
            assert value.strip().startswith("var(--") or value.strip() in ("inherit", "0.875em"), line


def test_a_type_scale_file_without_the_scale_is_refused(tmp_path):
    root = make_tree(tmp_path)
    write(root / "wizard" / "src" / "css" / "type.css", ":root { --other: 1px; }\n")
    assert faults_of(root) == ["wizard/src/css/type.css:1: no :root rule with the type scale to "
                               "make docs.css from"]


def test_a_panel_css_without_the_wizard_rule_is_refused(tmp_path):
    root = make_tree(tmp_path)
    write(root / "wizard" / "src" / "css" / "panel.css", "#other { --bg: #fff; }\n")
    assert faults_of(root) == ["wizard/src/css/panel.css:1: no #wizard rule with colours to make "
                               "docs.css from"]


# ---- published.json --------------------------------------------------------------------------

def test_published_addresses_only_grow(tmp_path):
    links = "export const DOCS_LINKS = { a: '/docs/b', b: \"/docs/ref#the-h2-family-the-bambu-lab-h2s\", c: '/docs' };\n"
    root = make_tree(tmp_path, published=["gone#kept-forever"], docs_links=links)
    published = json.loads(render.render(root).outputs[render.published_path(root)])
    assert published["addresses"] == ["b", "gone#kept-forever", "index",
                                      "ref#the-h2-family-the-bambu-lab-h2s"]
    assert published["about"] == "x"


def test_published_json_is_not_rewritten_when_nothing_is_new(tmp_path):
    root = make_tree(tmp_path, published=["ref#the-h2-family-the-bambu-lab-h2s"])
    assert render.published_path(root) not in render.render(root).outputs


# ---- the render check, writing, and the stub pictures ---------------------------------------

def write_all(root):
    assert render.main(["--root", str(root)]) == 0


def test_the_render_check_names_each_output_that_differs(tmp_path, capsys):
    root = make_tree(tmp_path)
    write_all(root)
    capsys.readouterr()
    assert render.main(["--root", str(root), "--check"]) == 0
    write(root / "docs" / "user" / "pages" / "b.md", HOWTO_B + "\nMore.\n")
    assert render.main(["--root", str(root), "--check"]) == 1
    out = capsys.readouterr().out
    assert "front/src/penguin_front/docs_pages/b.html differs from its sources" in out
    assert "docs_pages/a.html" not in out


def test_rendering_removes_the_page_of_a_removed_source_and_the_check_names_it(tmp_path, capsys):
    root = make_tree(tmp_path)
    write_all(root)
    stray = render.pages_dir(root) / "old.html"
    write(stray, "<html></html>")
    assert render.main(["--root", str(root), "--check"]) == 1
    assert "docs_pages/old.html has no source" in capsys.readouterr().out
    write_all(root)
    assert not stray.exists()


def test_a_run_with_faults_writes_nothing_and_exits_1(tmp_path, capsys):
    root = make_tree(tmp_path, pages={"b": HOWTO_B + "\n#### deep\n"})
    assert render.main(["--root", str(root)]) == 1
    assert "docs/user/pages/b.md:5: no heading deeper than ###" in capsys.readouterr().out
    assert not list(render.pages_dir(root).glob("*.html"))
    assert not (render.assets_dir(root) / "docs.css").exists()


def test_stub_pictures_are_grey_files_of_the_listed_size_written_only_when_missing(tmp_path):
    pictures = [{"name": "shot", "shows": "s", "width": 480, "pages": ["a"], "reach": ""},
                {"name": "narrow", "shows": "n", "width": 320, "pages": [], "reach": ""}]
    root = make_tree(tmp_path, pictures=pictures)
    kept = (render.pictures_dir(root) / "shot.png").read_bytes()
    assert render.stub_pictures(root) == [render.pictures_dir(root) / "narrow.png"]
    assert render.png_size((render.pictures_dir(root) / "narrow.png").read_bytes()) == (640, 400)
    assert (render.pictures_dir(root) / "shot.png").read_bytes() == kept


def test_the_pinned_library_versions_are_checked():
    assert render.check_versions(lambda name: render.PINNED[name]) == []
    assert render.check_versions(lambda name: "9.9.9") == [
        "markdown-it-py is 9.9.9; the renderer is pinned to 3.0.0",
        "mdit-py-plugins is 9.9.9; the renderer is pinned to 0.4.0",
    ]
