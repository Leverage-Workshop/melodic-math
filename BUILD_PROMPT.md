# Claude Code Course Build Prompt (Subagent Orchestration)

Copy and paste the prompt below into Claude Code at the root of your Mintlify repository after unzipping all starter files and installing your Python `.venv` and `abcjs`.

---

```text
Read `CLAUDE.md`, `docs.json`, `scripts/music_helper.py`, `.claude/skills/music-theory-midi/SKILL.md`, and `.claude/agents/lesson-builder.md` first so you have the full curriculum structure, tooling rules, and custom subagent configuration.

Your goal is to build out the complete "The Cheiron & MXM Blueprint" Mintlify course by delegating module authoring to the `lesson-builder` subagent in parallel batches. Execute this in 3 phases:

### Phase 1: Scaffold & Verify Environment
1. Inspect `docs.json` and create every missing `.mdx` page path with valid Mintlify YAML frontmatter (`title`, `description`, `icon`) and placeholder headings so the entire navigation tree exists.
2. Verify that `.venv` has `music21`, `mingus`, `mido`, `pretty_midi`, and `pronouncing` installed, and confirm `snippets/SheetMusicPlayer.jsx` is present.
3. Run `npx mint broken-links` to confirm the baseline skeleton builds with zero broken routes.

### Phase 2: Delegate Module Builds to `lesson-builder` Subagents
Spawn `lesson-builder` subagents in parallel batches (3–4 subagents per batch). Each `lesson-builder` subagent already has the full 5-part lesson template, Exa/YouTube/Lyrics/FL Studio/Excalidraw grounding rules, and the `music-theory-midi` skill preloaded—pass each subagent only its assigned file paths and module focus:

- **Batch A (Part 1 — Melodic Math & Songwriting):**
  - `lesson-builder` #1: Orientation + Module 1 (`index.mdx`, `curriculum/setup-and-workflow.mdx`, `songwriting/*`)
  - `lesson-builder` #2: Module 2 (`lyrics/*`)
  - `lesson-builder` #3: Module 3 (`architecture/*`)

- **Batch B (Part 2 — FL Studio Production Labs):**
  - `lesson-builder` #4: Module 4 (`fl-studio/template-routing-and-busses.mdx`, `fl-studio/energy-curve-and-8-bar-rules.mdx`, `fl-studio/tempo-groove-and-swing.mdx`)
  - `lesson-builder` #5: Module 5 (`fl-studio/punchy-pop-drum-layering.mdx`, `fl-studio/shellback-bass-programming.mdx`, `fl-studio/sidechain-and-transient-shaping.mdx`)
  - `lesson-builder` #6: Module 6 (`fl-studio/supersaws-plucks-and-arps.mdx`, `fl-studio/funk-guitars-and-muted-chugs.mdx`, `fl-studio/transitions-risers-and-ear-candy.mdx`)
  - `lesson-builder` #7: Module 7 (`fl-studio/vocal-comping-tuning-and-timing.mdx`, `fl-studio/vocal-stacking-doubles-and-harmonies.mdx`, `fl-studio/vocal-chain-and-master-bus-polish.mdx`)

- **Batch C (Capstone & Reference Vault — run after Batches A & B finish):**
  - `lesson-builder` #8: Capstone (`capstone/*`) + Reference (`reference/*`). Instruct this subagent to scan `public/midi/` and auto-generate `reference/midi-library-index.mdx` cataloging every `.mid` file created by Subagents 1–7.

### Phase 3: Integration, Link Audit & Final Polish
Once all `lesson-builder` subagents complete:
1. Run `npx mint broken-links` across the entire repository and fix any broken internal page routes or missing `/public/images/` paths. Image links must include `/public`, because Mintlify does not serve `public/` at `/`. Mintlify does not serve `.mid` files at all, so link those at `https://raw.githubusercontent.com/Leverage-Workshop/melodic-math/main/public/midi/...` and run `node scripts/check_lessons.mjs` on every lesson to confirm that each file exists.
2. Spot-check MDX syntax across all files using the `mintlify-docs` MCP rules to ensure zero unclosed tags or invalid component props.
3. Summarize the completed course, total `.mid` and diagram assets generated, and remind me to run `npm install abcjs` if not yet installed.
```
