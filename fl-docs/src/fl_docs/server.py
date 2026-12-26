"""MCP server that lets an assistant search the FL Studio manual."""

from collections.abc import Iterator
from contextlib import contextmanager
from functools import lru_cache

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

from fl_docs.config import DB_PATH
from fl_docs.embed import LocalEmbedder
from fl_docs.search import Result, SearchIndex

MAX_PAGE_CHARS = 40_000
READ_ONLY = ToolAnnotations(read_only_hint=True, open_world_hint=False)

server = MCPServer(
    "fl-docs",
    instructions=(
        "Searches the official FL Studio manual installed on this computer. Use it for questions "
        "about FL Studio features, plugins, shortcuts, and MIDI or Piano roll scripting, and cite "
        "the source links it returns."
    ),
)


@lru_cache(maxsize=1)
def _index() -> SearchIndex:
    return SearchIndex(DB_PATH, LocalEmbedder())


@contextmanager
def _visible_errors() -> Iterator[None]:
    """MCP hides ordinary exceptions; pass on the ones that tell the user what to do."""
    try:
        yield
    except (FileNotFoundError, ValueError) as error:
        raise ToolError(str(error)) from error


def format_results(results: list[Result]) -> str:
    if not results:
        return "No matches in the FL Studio manual."
    return "\n\n---\n\n".join(
        f"## {r.breadcrumb}\nPage: {r.page}\nSource: {r.url}\n\n{r.text}" for r in results
    )


@server.tool(annotations=READ_ONLY)
def search_fl_docs(query: str, limit: int = 6) -> str:
    """Search the FL Studio manual by meaning and by exact words.

    Args:
        query: A question, feature, plugin or API name, such as "sidechain the bass to the kick".
        limit: How many excerpts to return, 1 to 25.
    """
    with _visible_errors():
        return format_results(_index().search(query, limit=limit))


@server.tool(annotations=READ_ONLY)
def get_fl_page(page: str, offset: int = 0) -> str:
    """Read a whole manual page, when a search excerpt is not enough.

    Args:
        page: The page path from a search result, such as "plugins/Sytrus.htm", or its title.
        offset: Character to start from, for the next part of a long page.
    """
    with _visible_errors():
        found = _index().get_page(page)
    if found is None:
        return f"No manual page called {page!r}. Use search_fl_docs to find its path."
    start = max(offset, 0)
    end = start + MAX_PAGE_CHARS
    more = f"\n\n[Page continues: call again with offset={end}]" if end < len(found.markdown) else ""
    return f"Source: {found.url}\n\n{found.markdown[start:end]}{more}"


def main() -> None:
    server.run("stdio")


if __name__ == "__main__":
    main()
