from fl_docs.chunk import chunk_page, plain_text
from fl_docs.convert import Page


def page(markdown):
    return Page(path="p.htm", title="Page", category="CAT", keywords="kw", markdown=markdown)


def test_splits_on_headings_with_breadcrumbs_and_anchors():
    chunks = chunk_page(page(
        "# Page\n\nIntro text.\n\n## A {#a}\n\nAlpha.\n\n### B\n\nBeta.\n\n## C {#c}\n\nGamma."))
    assert [c.breadcrumb for c in chunks] == ["Page", "Page > A", "Page > A > B", "Page > C"]
    assert [c.url.partition("#")[2] for c in chunks] == ["", "a", "a", "c"]
    assert chunks[1].text == "Alpha."


def test_keywords_only_on_first_chunk():
    chunks = chunk_page(page("# Page\n\nIntro.\n\n## A\n\nAlpha."))
    assert [c.keywords for c in chunks] == ["kw", ""]


def test_headings_without_a_body_are_dropped():
    assert [c.breadcrumb for c in chunk_page(page("# Page\n\n## A\n\n### B\n\nBeta."))] == [
        "Page > A > B"]


def test_hash_inside_code_fence_is_not_a_heading():
    chunks = chunk_page(page("# Page\n\n```\n# comment\nx = 1\n```"))
    assert len(chunks) == 1
    assert "# comment" in chunks[0].text


def test_long_sections_are_split_without_losing_text():
    lines = [f"- item{i} " + "word " * 20 for i in range(40)]
    chunks = chunk_page(page("# Page\n\n" + "\n".join(lines)), max_words=100)
    assert len(chunks) > 5
    assert all(len(plain_text(c.text).split()) <= 130 for c in chunks)
    joined = " ".join(c.text for c in chunks)
    assert all(f"item{i} " in joined for i in range(40))


def test_split_tables_repeat_their_header():
    rows = "\n".join(f"| fn{i} | " + "word " * 10 + "|" for i in range(30))
    chunks = chunk_page(page(f"# Page\n\n| Name | Use |\n| --- | --- |\n{rows}"), max_words=80)
    assert len(chunks) > 2
    assert all(c.text.startswith("| Name | Use |\n| --- | --- |") for c in chunks)


def test_split_nested_lists_keep_their_parent():
    items = "\n".join(f"  - child{i} " + "word " * 10 for i in range(20))
    chunks = chunk_page(page(f"# Page\n\n- **Parent menu**\n{items}"), max_words=60)
    assert len(chunks) > 2
    assert all(c.text.startswith("- **Parent menu**") for c in chunks)


def test_split_code_stays_fenced():
    code = "\n".join(f"call_{i}(a, b, c)" for i in range(60))
    chunks = chunk_page(page(f"# Page\n\n```\n{code}\n```"), max_words=50)
    assert len(chunks) > 2
    assert all(c.text.count("```") == 2 for c in chunks)


def test_one_giant_line_is_split():
    chunks = chunk_page(page("# Page\n\n" + "word " * 500), max_words=100)
    assert len(chunks) == 5


def test_plain_text_drops_markup():
    assert plain_text("- **Bold** [link](a.md#b) `code`") == "Bold link code"


def test_horizontal_rules_are_dropped():
    chunks = chunk_page(page("# Page\n\nIntro.\n\n---\n\n## A\n\n---"))
    assert [c.text for c in chunks] == ["Intro."]
