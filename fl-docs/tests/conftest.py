"""Shared fixtures. All HTML here is invented; none of it is copied from the real manual."""

import hashlib

import pytest

PAGE = """<!DOCTYPE html><html><head><title>Widget</title>
<meta name="keywords" content="Widget rack, Wobble"></head><body>
<table class="container"><tr><td><iframe src=""></iframe></td><td id="rightcol">
<p class="SubTopicOf">TOOLS &amp; THINGS
<h1>Widget Rack <i class="h1boxIcon"></i></h1>
<p>The <b>rack</b> holds widgets and
links to <a href="Other.htm#Knob_1">knobs</a> and <a href="missing.htm">nothing</a>.
<p><map name="M"><area title="1. Menu" href="#a"><area title="2. Swing" href="#b">
<area title="1. Menu" href="#a"><area title=""></map>
<img src="x.png" usemap="#M">
<p class="ytVideo"><iframe src="https://www.youtube.com/embed/abc123"></iframe>
<h2 id="swing">Swing</h2><ul><li><b>Amount</b> - how much<ul><li>Low<li>High</ul></ul>
<h3><a id="api"></a>API</h3>
<table><tr><th>Name</th><th>Use</th></tr><tr><td>do_it_now</td><td>a*b*c</td></tr></table>
<pre><code>def go():
    return 1</code></pre>
</td></tr></table></body></html>"""


@pytest.fixture
def help_dir(tmp_path):
    root = tmp_path / "Help"
    plugins = root / "html" / "plugins"
    plugins.mkdir(parents=True)
    (root / "html" / "widget.htm").write_text(PAGE, encoding="utf-8")
    (root / "html" / "other.htm").write_text(
        "<title>Other</title><h1>Knob Page</h1><p>"
        + "Turn the big knob clockwise to raise the filter cutoff of the bass. " * 2,
        encoding="utf-8",
    )
    (root / "html" / "WhatsNew.htm").write_text("<h1>Changes</h1><p>" + "old news " * 40)
    (root / "html" / "stub.htm").write_text("<h1>Stub</h1><p>Too short.")
    (plugins / "Fuzz Box.htm").write_text(
        "<h1>Fuzz Box</h1><p>" + "Distortion effect that makes guitars growl loudly. " * 3,
        encoding="utf-8",
    )
    return root


class FakeEmbedder:
    """Deterministic bag-of-words vectors, so tests need no model download."""

    name = "fake"
    dim = 32

    def _vector(self, text):
        buckets = [0.001] * self.dim
        for word in text.lower().split():
            index = hashlib.md5(word.encode()).digest()[0] % self.dim
            buckets = [v + (i == index) for i, v in enumerate(buckets)]
        return buckets

    def embed_documents(self, texts):
        return [self._vector(t) for t in texts]

    def embed_query(self, text):
        return self._vector(text)


@pytest.fixture
def embedder():
    return FakeEmbedder()
