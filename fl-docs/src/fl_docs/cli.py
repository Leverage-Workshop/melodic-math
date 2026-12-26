"""Command line: build, search, eval and serve."""

import argparse
import sys
from pathlib import Path

from fl_docs.build import build_index
from fl_docs.config import DATA_DIR, DB_PATH, DEFAULT_MODEL, PROJECT_DIR, find_help_dir
from fl_docs.embed import LocalEmbedder
from fl_docs.evaluate import evaluate, load_questions
from fl_docs.search import MODES, SearchIndex


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="fl-docs", description="Search the FL Studio manual locally.")
    parser.add_argument("--model", default=DEFAULT_MODEL, help="embedding model (default: %(default)s)")
    commands = parser.add_subparsers(dest="command", required=True)
    build = commands.add_parser("build", help="convert the installed help and index it")
    build.add_argument("--help-dir", type=Path, help="FL Studio Help folder (default: newest found)")
    search = commands.add_parser("search", help="search the index")
    search.add_argument("query")
    search.add_argument("-n", "--limit", type=int, default=6)
    search.add_argument("--mode", choices=MODES, default="hybrid")
    check = commands.add_parser("eval", help="score search against known questions")
    check.add_argument("--questions", type=Path, default=PROJECT_DIR / "eval" / "questions.json")
    commands.add_parser("serve", help="run the MCP server on stdio")
    return parser


def _run(args: argparse.Namespace) -> None:
    if args.command == "serve":
        from fl_docs.server import main as serve

        serve()
        return
    embedder = LocalEmbedder(args.model)
    if args.command == "build":
        help_dir = args.help_dir or find_help_dir()
        print(f"Reading {help_dir}")
        summary = build_index(help_dir, DATA_DIR, embedder)
        print(f"{summary.pages} pages -> {summary.markdown_dir}")
        print(f"{summary.chunks} chunks -> {summary.db_path}")
        return
    with SearchIndex(DB_PATH, embedder) as index:
        if args.command == "search":
            from fl_docs.server import format_results

            print(format_results(index.search(args.query, args.limit, args.mode)))
            return
        questions = load_questions(args.questions)
        for mode in MODES:
            report = evaluate(index, questions, mode)
            print(f"{mode:8} hit@1 {report.hit_at_1:.0%}  hit@5 {report.hit_at_5:.0%}  "
                  f"MRR {report.mrr:.2f}  missed: {'; '.join(report.missed) or 'none'}")


def main() -> None:
    try:
        _run(_parser().parse_args())
    except (FileNotFoundError, FileExistsError, ValueError) as error:
        sys.exit(f"fl-docs: {error}")


if __name__ == "__main__":
    main()
