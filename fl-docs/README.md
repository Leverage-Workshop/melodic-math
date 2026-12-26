# fl-docs

Turns the FL Studio offline help installed on your computer into Markdown and a local search index.
Everything runs on your machine: no API key, and nothing is uploaded.

The manual is Image-Line's copyrighted text. This folder holds only the tools. The generated files go
in `data/`, which is gitignored; keep it that way.

## Set up

You need [uv](https://docs.astral.sh/uv/) and FL Studio with its offline help installed.

```bash
cd fl-docs
uv run fl-docs build
```

The first build downloads the embedding model into `data/models`. Run `build` again after an FL Studio
update. It reads the newest installed version unless you pass `--help-dir` or set `FL_STUDIO_HELP_DIR`.

## Use

```bash
uv run fl-docs search "how do I make the bass duck under the kick"
uv run fl-docs search OnMidiMsg --mode keyword
uv run fl-docs eval     # score search against eval/questions.json
uv run pytest --cov=fl_docs
```

**In Claude Code:** the repo's `.mcp.json` registers an `fl-docs` server with two tools:

- `search_fl_docs` returns the best excerpts with links to the online manual.
- `get_fl_page` returns a whole page.

**In your own code:** `data/fl-docs.db` is a SQLite file. `pages` and `chunks` hold the text,
`chunks_fts` is the keyword index, and `chunks_vec` holds the vectors
([sqlite-vec](https://github.com/asg017/sqlite-vec)). Row ids match across the three `chunks` tables.
Embed queries with the model named in the `meta` table.

## How it works

1. `convert.py` cleans each help page and writes Markdown. It keeps the hover labels from screenshots
   and turns embedded videos into links. It skips the changelog, test pages and backup copies.
2. `chunk.py` splits pages at headings, then splits long sections. Continued tables repeat their header
   and continued lists repeat their parent item.
3. `build.py` embeds each chunk and writes the database. A failed build leaves the old one in place.
4. `search.py` runs a keyword search and a vector search, then merges the two rankings.

## Search quality

Share of questions with a right page in the top five results, using the default model and FL Studio 2026:

| Questions | Hybrid | Keyword only | Vector only |
|---|---|---|---|
| `eval/questions.json` (40, used for tuning) | 92% | 85% | 88% |
| `eval/heldout.json` (20, not used for tuning) | 80% | 80% | 85% |

These sets are small, so treat gaps of a few points as noise. Score the second set with
`uv run fl-docs eval --questions eval/heldout.json`.

## Options

Set `FL_DOCS_MODEL` to use another [fastembed](https://github.com/qdrant/fastembed) model, then rebuild.
`FL_DOCS_DATA_DIR` moves the `data` folder.
