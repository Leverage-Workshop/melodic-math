import sqlite3

import pytest

from fl_docs.build import build_index
from fl_docs.search import SearchIndex


@pytest.fixture
def index(help_dir, tmp_path, embedder):
    summary = build_index(help_dir, tmp_path / "data", embedder)
    assert summary.pages == 3
    with SearchIndex(summary.db_path, embedder) as opened:
        yield opened


def test_writes_markdown_with_front_matter(help_dir, tmp_path, embedder):
    build_index(help_dir, tmp_path / "data", embedder)
    text = (tmp_path / "data" / "markdown" / "plugins" / "Fuzz Box.md").read_text()
    assert text.startswith('---\ntitle: "Fuzz Box"\n')


def test_rebuild_replaces_stale_markdown(help_dir, tmp_path, embedder):
    build_index(help_dir, tmp_path / "data", embedder)
    (help_dir / "html" / "other.htm").unlink()
    summary = build_index(help_dir, tmp_path / "data", embedder)
    assert summary.pages == 2
    assert not (tmp_path / "data" / "markdown" / "other.md").exists()


def test_refuses_to_clear_a_folder_it_did_not_make(help_dir, tmp_path, embedder):
    mine = tmp_path / "data" / "markdown" / "notes.md"
    mine.parent.mkdir(parents=True)
    mine.write_text("mine")
    with pytest.raises(FileExistsError):
        build_index(help_dir, tmp_path / "data", embedder)
    assert mine.read_text() == "mine"


@pytest.mark.parametrize("mode", ["hybrid", "keyword", "vector"])
def test_finds_the_right_page(index, mode):
    assert index.search("distortion effect guitars growl", mode=mode)[0].page == "plugins/Fuzz Box.htm"


def test_finds_exact_api_name(index):
    assert index.search("do_it_now", mode="keyword")[0].breadcrumb == "Widget Rack > Swing > API"


@pytest.mark.parametrize("query", ['"unbalanced', "a AND (", "col:umn*", "NEAR(", "'; DROP TABLE chunks"])
def test_query_syntax_is_treated_as_text(index, query):
    index.search(query)


@pytest.mark.parametrize("query,limit", [("", 5), ("   ", 5), ("x", 0), ("x", 1000), ("x" * 5000, 5)])
def test_rejects_bad_input(index, query, limit):
    with pytest.raises(ValueError):
        index.search(query, limit=limit)


def test_rejects_unknown_mode(index):
    with pytest.raises(ValueError):
        index.search("fuzz", mode="psychic")


def test_limit_is_respected(index):
    assert len(index.search("widget rack swing", limit=2)) == 2


@pytest.mark.parametrize("name", ["plugins/Fuzz Box.htm", "plugins/Fuzz Box.md", "fuzz box", "Fuzz Box#x"])
def test_get_page_accepts_loose_names(index, name):
    assert index.get_page(name).title == "Fuzz Box"


def test_get_page_unknown(index):
    assert index.get_page("nope") is None


def test_missing_index_explains_how_to_build(tmp_path, embedder):
    with pytest.raises(FileNotFoundError, match="fl-docs build"):
        SearchIndex(tmp_path / "none.db", embedder)


def test_model_mismatch_is_detected(help_dir, tmp_path, embedder):
    summary = build_index(help_dir, tmp_path / "data", embedder)
    other = type(embedder)()
    other.name = "different"
    with pytest.raises(ValueError, match="fl-docs build"):
        SearchIndex(summary.db_path, other)


def test_index_is_opened_read_only(index):
    with pytest.raises(sqlite3.OperationalError):
        index._db.execute("DELETE FROM chunks")


def test_one_page_cannot_crowd_out_the_others(help_dir, tmp_path, embedder):
    sections = "".join(f"<h2>Growl {i}</h2><p>guitars growl loudly number{i}" for i in range(8))
    (help_dir / "html" / "crowd.htm").write_text(f"<h1>Growl</h1>{sections}")
    summary = build_index(help_dir, tmp_path / "data", embedder)
    with SearchIndex(summary.db_path, embedder) as opened:
        top = [r.page for r in opened.search("guitars growl", limit=3)]
        assert top.count("crowd.htm") == 2
        # When nothing else is left, the rest of the page still fills the list.
        assert len(opened.search("guitars growl", limit=10)) == 10
