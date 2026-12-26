# melodic-math

## FL Studio questions

Use the `fl-docs` MCP server before searching online. It searches the official FL Studio manual installed
on this computer.

1. Call `search_fl_docs` first for anything about FL Studio: features, plugins, shortcuts, settings, and
   MIDI or Piano roll scripting. If the results miss, try again with FL Studio's own terms.
2. Call `get_fl_page` when an excerpt is not enough.
3. Search online only if the manual does not answer the question, or for things it does not cover, such as
   release news, forum fixes or third-party plugins. Say when an answer came from outside the manual.

If the server reports a missing index, run `uv run fl-docs build` in `fl-docs/`.

Never commit `fl-docs/data/` or copy manual text into the repo. It is Image-Line's copyrighted content and
this repo is public.
