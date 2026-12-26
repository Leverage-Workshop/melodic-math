import pytest

from fl_docs.convert import convert_help


@pytest.fixture
def pages(help_dir):
    return {p.path: p for p in convert_help(help_dir)}


def test_skips_changelog_and_stubs(pages):
    assert sorted(pages) == ["other.htm", "plugins/Fuzz Box.htm", "widget.htm"]


def test_extracts_metadata(pages):
    page = pages["widget.htm"]
    assert (page.title, page.category, page.keywords) == (
        "Widget Rack", "TOOLS & THINGS", "Widget rack, Wobble")
    assert "TOOLS & THINGS" not in page.markdown


def test_url_is_quoted(pages):
    assert pages["plugins/Fuzz Box.htm"].url.endswith("/html/plugins/Fuzz%20Box.htm")


def test_headings_survive_layout_table_with_anchors(pages):
    lines = pages["widget.htm"].markdown.splitlines()
    assert "# Widget Rack" in lines
    assert "## Swing {#swing}" in lines
    assert "### API {#api}" in lines


def test_links_point_at_markdown_and_dead_links_are_unwrapped(pages):
    md = pages["widget.htm"].markdown
    assert "The **rack** holds widgets and links to [knobs](other.md#Knob_1) and nothing." in md


def test_image_map_labels_and_videos_become_text(pages):
    md = pages["widget.htm"].markdown
    assert "Screenshot labels: 1. Menu; 2. Swing" in md
    assert "https://www.youtube.com/watch?v=abc123" in md


def test_tables_and_code_are_not_escaped(pages):
    md = pages["widget.htm"].markdown
    assert "| do_it_now | a*b*c |" in md
    assert "def go():\n    return 1" in md


def test_layout_tables_holding_headings_are_unwrapped(help_dir):
    (help_dir / "html" / "cols.htm").write_text(
        "<h1>Cols</h1><table><tr><td><h2>Left</h2><p>" + "word " * 30 + "</td></tr></table>")
    page = next(p for p in convert_help(help_dir) if p.path == "cols.htm")
    assert "## Left" in page.markdown.splitlines()


def test_missing_help_dir_is_a_clear_error(tmp_path):
    with pytest.raises(FileNotFoundError, match="html"):
        convert_help(tmp_path)


def test_headerless_tables_holding_lists_are_unwrapped(help_dir):
    (help_dir / "html" / "list.htm").write_text(
        "<h1>L</h1><table><tr><td><ul><li>One<li>Two</ul>" + "word " * 30 + "</td></tr></table>")
    page = next(p for p in convert_help(help_dir) if p.path == "list.htm")
    assert "- One" in page.markdown.splitlines()


def test_navigation_links_inside_headings_are_removed(help_dir):
    (help_dir / "html" / "nav.htm").write_text(
        '<h1>Nav</h1><h2>Options <a href="#top">[return]</a></h2><p>' + "word " * 30)
    page = next(p for p in convert_help(help_dir) if p.path == "nav.htm")
    assert "## Options" in page.markdown.splitlines()
