"""Split Markdown pages into heading-sized chunks that make sense on their own."""

import re
from collections.abc import Iterator
from dataclasses import dataclass

from fl_docs.convert import Page

MAX_WORDS = 220
CONTEXT_WORDS = 20
HEADING = re.compile(r"^(#{1,4}) +(.*?)(?: *\{#([^}]*)\})?$")
FENCE = "```"


@dataclass(frozen=True)
class Chunk:
    page: str
    title: str
    category: str
    breadcrumb: str
    url: str
    text: str
    keywords: str = ""

    @property
    def embedding_text(self) -> str:
        return f"{self.breadcrumb}\n{plain_text(self.text)}"


@dataclass(frozen=True)
class _Section:
    trail: tuple[str, ...]
    anchor: str
    lines: tuple[str, ...]


def plain_text(markdown: str) -> str:
    """The words a reader sees, without link targets or Markdown punctuation."""
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", markdown)
    text = re.sub(r"\*\*|`|(?m:^\s*(?:- |#+ ))|\|(?:\s*-{3,}\s*\|)+", " ", text)
    return " ".join(text.replace("|", " ").split())


def chunk_page(page: Page, max_words: int = MAX_WORDS) -> list[Chunk]:
    pieces = [
        (section, text)
        for section in _sections(page)
        for text in _split(section.lines, max_words)
        if plain_text(text)
    ]
    return [
        Chunk(
            page=page.path,
            title=page.title,
            category=page.category,
            breadcrumb=" > ".join(section.trail),
            url=page.url + (f"#{section.anchor}" if section.anchor else ""),
            text=text,
            keywords=page.keywords if index == 0 else "",
        )
        for index, (section, text) in enumerate(pieces)
    ]


def _sections(page: Page) -> Iterator[_Section]:
    stack: tuple[tuple[int, str, str], ...] = ()
    lines: list[str] = []
    fenced = False

    def current() -> _Section:
        names = tuple(name for _, name, _ in stack if name != page.title)
        anchor = next((a for _, _, a in reversed(stack) if a), "")
        return _Section((page.title, *names), anchor, tuple(lines))

    for line in page.markdown.splitlines():
        if line.lstrip().startswith(FENCE):
            fenced = not fenced
        match = None if fenced else HEADING.match(line)
        if not match:
            if fenced or line != "---":
                lines.append(line)
            continue
        yield current()
        lines = []
        level, name = len(match[1]), plain_text(match[2])
        stack = (*(item for item in stack if item[0] < level), (level, name, match[3] or ""))
    yield current()


def _split(lines: tuple[str, ...], max_words: int) -> Iterator[str]:
    """Pack whole lines into chunks, repeating the context a continuation would lose."""
    packed: list[str] = []
    count = 0
    fenced = False
    context: tuple[str, ...] = ()
    for index, line in enumerate(lines):
        is_fence = line.lstrip().startswith(FENCE)
        for part in _split_line(line, max_words):
            words = len(plain_text(part).split())
            if count and count + words > max_words and not is_fence:
                yield _join(packed, fenced)
                packed = [FENCE] if fenced else list(context_for(context, line))
                count = 0
            packed.append(part)
            count += words
        fenced = fenced != is_fence
        context = () if fenced else _next_context(context, lines, index)
    if count:
        yield _join(packed, fenced)


def _join(lines: list[str], fenced: bool) -> str:
    return "\n".join([*lines, FENCE] if fenced else lines).strip("\n")


def _split_line(line: str, max_words: int) -> list[str]:
    words = line.split(" ")
    if len(words) <= max_words:
        return [line]
    return [" ".join(words[i:i + max_words]) for i in range(0, len(words), max_words)]


def _indent(line: str) -> int:
    return len(line) - len(line.lstrip())


def _next_context(context: tuple[str, ...], lines: tuple[str, ...], index: int) -> tuple[str, ...]:
    """Table header rows or parent list items that later lines depend on."""
    line = lines[index]
    if line.startswith("|"):
        starts_table = index == 0 or not lines[index - 1].startswith("|")
        return lines[index:index + 2] if starts_table else context
    if not line.strip():
        return context
    if line.lstrip().startswith("- "):
        parents = tuple(c for c in context if not c.startswith("|") and _indent(c) < _indent(line))
        return (*parents, " ".join(line.split(" ")[: _indent(line) + CONTEXT_WORDS]))
    return context if _indent(line) else ()


def context_for(context: tuple[str, ...], line: str) -> tuple[str, ...]:
    if line.startswith("|"):
        return context if context and context[0].startswith("|") else ()
    return tuple(c for c in context if not c.startswith("|") and _indent(c) < _indent(line))
