---
name: music-theory-midi
description: Verify chord progressions, Roman numerals, lyric syllable symmetry, vowel openness, and export playable .mid files for FL Studio using scripts/music_helper.py. Trigger whenever writing music theory examples, analyzing Max Martin lyrics, or creating MIDI exercises for lessons.
---

# Music Theory, Lyric Math & MIDI Helper Skill

Always run `scripts/music_helper.py` using the project's Python virtual environment (`.venv/bin/python` on WSL/macOS/Linux or `.venv\Scripts\python.exe` on Windows) rather than computing intervals, chord spellings, or syllable counts mentally.

## 1. CLI Commands (`scripts/music_helper.py`)

### Analyze Chord Progressions & Export Chord MIDI
Verifies note spellings (`mingus`), Roman numeral harmonic function (`music21`), MIDI pitch numbers, and optionally writes a multi-bar `.mid` file (`pretty_midi`).

```bash
python scripts/music_helper.py chords \
  --tonic F \
  --mode minor \
  --progression Fm Db Ab Eb \
  --bpm 120 \
  --midi-out public/midi/architecture/f-minor-pop-loop.mid
```

### Analyze "Melodic Math" Lyric Symmetry & Vowel Openness
Uses the CMU Pronouncing Dictionary (`pronouncing`) to compute exact syllable counts per line, lexical stress grids (`1`=primary, `2`=secondary, `0`=unstressed), and open vs. closed vowel ratios.

```bash
python scripts/music_helper.py lyrics \
  --lines "My loneliness is killing me" "I must confess I still believe"
```

### Export Pop Drum Groove MIDI (4-on-the-Floor + 16th Swing)
Generates a GM-mapped drum pattern (`36`=Kick, `38`=Snare, `42`=Closed Hat, `46`=Open Hat) via `mido` ready for FL Studio's Channel Rack or Piano Roll.

```bash
python scripts/music_helper.py drums \
  --bpm 120 \
  --bars 4 \
  --swing 0.08 \
  --midi-out public/midi/fl-studio/pop-drum-groove.mid
```

## 2. Importing Functions for Custom Topline Melodies
When generating custom topline melodies or basslines, run a quick one-liner importing `export_melody_midi`:

```bash
python -c "from scripts.music_helper import export_melody_midi; export_melody_midi('public/midi/songwriting/hook-motif.mid', [('C5', 0.0, 0.5, 105), ('D5', 0.5, 0.5, 95), ('E5', 1.0, 1.0, 110)], bpm=122)"
```

## 3. Rules When Building Lessons
- Save all exported MIDI files under `public/midi/<module-folder>/<lesson-slug>.mid`.
- Link them in MDX with their GitHub URL (e.g., `[Download MIDI Pattern](https://raw.githubusercontent.com/Leverage-Workshop/melodic-math/main/public/midi/songwriting/hook-motif.mid)`). Hosted Mintlify does not serve `.mid` files, so `/public/midi/...` links work only in local preview.
- If rendering sheet music and in-browser synth audio with `abcjs`, verify the pitches and key signature with `music21` first so the ABC notation matches the exported `.mid` file.
