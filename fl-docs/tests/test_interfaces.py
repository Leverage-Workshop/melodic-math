"""The command line, the MCP tools, evaluation and help folder discovery."""

import json
import sys

import pytest
from mcp.server.mcpserver.exceptions import ToolError

from fl_docs import cli, config, server
from fl_docs.build import build_index
from fl_docs.evaluate import Question, evaluate, load_questions
from fl_docs.search import SearchIndex


@pytest.fixture
def index(help_dir, tmp_path, embedder):
    summary = build_index(help_dir, tmp_path / "data", embedder)
    with SearchIndex(summary.db_path, embedder) as opened:
        yield opened


@pytest.fixture
def run(monkeypatch, tmp_path, embedder):
    monkeypatch.setattr(cli, "LocalEmbedder", lambda name: embedder)
    monkeypatch.setattr(cli, "DATA_DIR", tmp_path / "data")
    monkeypatch.setattr(cli, "DB_PATH", tmp_path / "data" / "fl-docs.db")

    def invoke(*args):
        monkeypatch.setattr(sys, "argv", ["fl-docs", *map(str, args)])
        cli.main()

    return invoke


def test_cli_build_search_and_eval(run, help_dir, tmp_path, capsys):
    run("build", "--help-dir", help_dir)
    assert "3 pages" in capsys.readouterr().out
    run("search", "guitars growl", "-n", 1)
    assert "Page: plugins/Fuzz Box.htm" in capsys.readouterr().out
    questions = tmp_path / "q.json"
    questions.write_text(json.dumps([{"query": "guitars growl", "pages": ["plugins/Fuzz Box.htm"]}]))
    run("eval", "--questions", questions)
    assert capsys.readouterr().out.count("hit@1 100%") == 3


def test_cli_reports_errors_without_a_traceback(run):
    with pytest.raises(SystemExit, match="fl-docs build"):
        run("search", "x")


def test_mcp_tools(index, monkeypatch):
    monkeypatch.setattr(server, "_index", lambda: index)
    assert "Source: https://" in server.search_fl_docs("guitars growl")
    assert "# Fuzz Box" in server.get_fl_page("Fuzz Box")
    assert "search_fl_docs" in server.get_fl_page("nope")


def test_mcp_long_pages_are_paged(index, monkeypatch):
    monkeypatch.setattr(server, "_index", lambda: index)
    monkeypatch.setattr(server, "MAX_PAGE_CHARS", 50)
    first = server.get_fl_page("Fuzz Box")
    assert "offset=50" in first
    assert server.get_fl_page("Fuzz Box", offset=50) != first


def test_no_results_message():
    assert "No matches" in server.format_results([])


def test_evaluate_reports_misses(index):
    report = evaluate(index, [Question("guitars growl", ("other.htm",))], "keyword")
    assert (report.hit_at_1, report.missed) == (0, ("guitars growl",))


def test_evaluate_rejects_bad_question_sets(index):
    with pytest.raises(ValueError, match="gone.htm"):
        evaluate(index, [Question("x", ("gone.htm",))], "keyword")
    with pytest.raises(ValueError):
        evaluate(index, [], "keyword")


def test_shipped_questions_load():
    assert len(load_questions(config.PROJECT_DIR / "eval" / "questions.json")) >= 30


def test_newest_install_is_found(tmp_path, monkeypatch):
    for name in ("FL Studio 2025", "FL Studio 2026", "FL Studio ASIO"):
        (tmp_path / name / "Help" / "html").mkdir(parents=True)
    monkeypatch.delenv("FL_STUDIO_HELP_DIR", raising=False)
    monkeypatch.setattr(config, "INSTALL_ROOTS", (tmp_path,))
    assert config.find_help_dir() == tmp_path / "FL Studio 2026" / "Help"
    monkeypatch.setenv("FL_STUDIO_HELP_DIR", str(tmp_path))
    assert config.find_help_dir() == tmp_path


def test_no_install_is_a_clear_error(monkeypatch):
    monkeypatch.delenv("FL_STUDIO_HELP_DIR", raising=False)
    monkeypatch.setattr(config, "INSTALL_ROOTS", ())
    with pytest.raises(FileNotFoundError, match="FL_STUDIO_HELP_DIR"):
        config.find_help_dir()


def test_mcp_errors_keep_their_message(index, monkeypatch, tmp_path, embedder):
    monkeypatch.setattr(server, "_index", lambda: index)
    with pytest.raises(ToolError, match="Query must be"):
        server.search_fl_docs("")
    monkeypatch.setattr(server, "_index", lambda: SearchIndex(tmp_path / "none.db", embedder))
    with pytest.raises(ToolError, match="fl-docs build"):
        server.get_fl_page("x")
