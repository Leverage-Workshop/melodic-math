"""Convert the FL Studio help HTML into clean Markdown pages."""

import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote, unquote

from bs4 import BeautifulSoup, Tag
from markdownify import markdownify

from fl_docs.config import ONLINE_MANUAL

HEADINGS = ("h1", "h2", "h3", "h4")
MIN_WORDS = 15
# Test pages, the changelog, the search page and leftover working copies of a plugin page.
EXCLUDED = re.compile(r"^(A-|WhatsNew|search_results)|( - backup|_modified\d*)\.htm$", re.I)


@dataclass(frozen=True)
class Page:
    path: str
    title: str
    category: str
    keywords: str
    markdown: str

    @property
    def url(self) -> str:
        return ONLINE_MANUAL + quote(self.path)


def convert_help(help_dir: Path) -> list[Page]:
    """Convert every useful page below `help_dir`/html."""
    root = Path(help_dir) / "html"
    if not root.is_dir():
        raise FileNotFoundError(f"No html folder in {help_dir}")
    files = [
        file
        for pattern in ("*.htm", "plugins/*.htm", "gopher/*.htm")
        for file in sorted(root.glob(pattern))
        if not EXCLUDED.search(file.name)
    ]
    known = {(rel := file.relative_to(root).as_posix()).lower(): rel for file in files}
    pages = (convert_page(file.read_bytes(), rel, known) for rel, file in zip(known.values(), files))
    return [page for page in pages if len(page.markdown.split()) >= MIN_WORDS]


def convert_page(html: bytes, path: str, known: Mapping[str, str]) -> Page:
    soup = BeautifulSoup(html, "html5lib", from_encoding="utf-8")
    body = soup.find(id="rightcol") or soup.body
    # The content cell is a <td>; converting it as one would flatten every heading.
    body.name = "div"

    category = " ".join(_text(tag.extract()) for tag in body.find_all("p", class_="SubTopicOf"))
    keywords = soup.find("meta", attrs={"name": "keywords"})
    _replace_media(soup, body)
    _unwrap_layout_tables(body)
    _rewrite_links(body, path, known)
    _collapse_whitespace(body)
    _label_headings(body)

    heading = next((t for tag in body.find_all("h1") if (t := _heading_text(tag))), "")
    title = heading or (_text(soup.title) if soup.title else "") or Path(path).stem
    markdown = markdownify(
        str(body), heading_style="ATX", bullets="-", escape_asterisks=False, escape_underscores=False
    )
    return Page(
        path=path,
        title=title,
        category=category,
        keywords=_squash(str(keywords.get("content", ""))) if keywords else "",
        markdown=_tidy(markdown),
    )


def _squash(text: str) -> str:
    return " ".join(text.split())


def _text(tag: Tag) -> str:
    return _squash(tag.get_text(" "))


def _heading_text(tag: Tag) -> str:
    return re.sub(r"\s*\{#[^}]*\}$", "", _text(tag))


def _replace_media(soup: BeautifulSoup, body: Tag) -> None:
    """Keep the words hidden in image maps and the video links; drop everything else."""
    maps = {
        str(tag.get("name", "")).lower(): _area_labels(tag) for tag in soup.find_all("map")
    }
    for image in body.find_all("img"):
        labels = maps.get(str(image.get("usemap", "")).lstrip("#").lower())
        if labels:
            note = soup.new_tag("p")
            note.string = f"Screenshot labels: {'; '.join(labels)}"
            image.replace_with(note)
        else:
            image.decompose()
    for frame in body.find_all("iframe"):
        video = re.search(r"youtube(?:-nocookie)?\.com/embed/([\w-]+)", str(frame.get("src", "")))
        if video:
            frame.replace_with(f"Video: https://www.youtube.com/watch?v={video.group(1)}")
    for tag in body.find_all(["script", "style", "iframe", "map"]):
        tag.decompose()


def _area_labels(image_map: Tag) -> list[str]:
    labels = (_squash(str(area.get("title", ""))) for area in image_map.find_all("area"))
    return list(dict.fromkeys(label for label in labels if label))


def _unwrap_layout_tables(body: Tag) -> None:
    """Tables that hold headings, code, or lists without a header row are layout, not data."""
    for table in body.find_all("table"):
        lists_only = table.find(["ul", "ol"]) and not table.find("th")
        if lists_only or table.find([*HEADINGS, "table", "pre"]):
            parts = [t for t in table.find_all(["tbody", "thead", "tr", "td", "th"])
                     if t.find_parent("table") is table]
            for part in [table, *parts]:
                part.name = "div"


def _rewrite_links(body: Tag, path: str, known: Mapping[str, str]) -> None:
    here = Path(path).parent
    for link in body.find_all("a", href=True):
        href = str(link["href"]).strip()
        if re.match(r"(https?|mailto):", href, re.I):
            continue
        target, _, anchor = unquote(href).replace("\\", "/").partition("#")
        if not target:
            continue
        # Links use both page-relative and html-root-relative paths, with loose casing.
        parts = [p for p in (here / target).parts if p != "."]
        while ".." in parts:
            index = parts.index("..")
            parts = parts[: max(index - 1, 0)] + parts[index + 1:]
        found = known.get("/".join(parts).lower())
        if found is None:
            link.unwrap()
            continue
        up = "../" if here != Path(".") else ""
        link["href"] = quote(f"{up}{Path(found).with_suffix('.md').as_posix()}") + (
            f"#{anchor}" if anchor else ""
        )


def _collapse_whitespace(body: Tag) -> None:
    """HTML ignores source line breaks, so drop them; every Markdown line is then one block."""
    for text in body.find_all(string=re.compile(r"\s{2,}|[\n\t\r\xa0]")):
        if not text.find_parent("pre"):
            text.replace_with(re.sub(r"\s+", " ", text))


def _label_headings(body: Tag) -> None:
    """Write each heading's anchor into its text as {#id}, for deep links later."""
    for heading in body.find_all(HEADINGS):
        for link in heading.find_all("a", href=re.compile("^#")):
            if _text(link).startswith("["):
                link.decompose()
        inner = heading.find(["a", "span"], id=True) or heading.find("a", attrs={"name": True})
        before = heading.find_previous_sibling()
        anchor = heading.get("id") or (inner and (inner.get("id") or inner.get("name")))
        if not anchor and before is not None and before.name == "a" and not _text(before):
            anchor = before.get("id") or before.get("name")
        if anchor and _text(heading):
            heading.append(f" {{#{anchor}}}")


def _tidy(markdown: str) -> str:
    lines = [line.rstrip() for line in markdown.splitlines()]
    text = re.sub(r"\n{3,}", "\n\n", "\n".join(lines))
    return re.sub(r"(?m)^(#+) +(.*?) +(\{#[^}]*\})$", r"\1 \2 \3", text).strip() + "\n"
