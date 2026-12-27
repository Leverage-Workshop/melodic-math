"""
Music Theory, Melodic Math Lyric Analyzer & MIDI Exporter for FL Studio.
Designed to be run by Claude Code while building the Max Martin & MXM Mintlify course.

Dependencies:
    pip install music21 mingus mido pretty_midi pronouncing
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Dict, List, Tuple

import mido
from mido import Message, MetaMessage, MidiFile, MidiTrack
import pretty_midi
import pronouncing
from music21 import chord, key, roman
import mingus.core.chords as mingus_chords
import mingus.core.notes as mingus_notes


OPEN_VOWELS = {"AA", "AE", "AH", "AO", "AW", "AY", "EH", "EY", "OW", "OY"}
CLOSED_VOWELS = {"IH", "IY", "UH", "UW", "ER"}


def voice_ascending(notes: List[str], octave: int) -> List[str]:
    """
    Stack chord tones upward from the bass so root-position chords stay in root position.
    Example: voice_ascending(["Ab", "C", "Eb"], 4) -> ["Ab4", "C5", "Eb5"]
    """
    voiced: List[str] = []
    current_octave = octave
    previous = -1
    for name in notes:
        pitch_class = mingus_notes.note_to_int(name)
        if pitch_class <= previous:
            current_octave += 1
        previous = pitch_class
        voiced.append(f"{name}{current_octave}")
    return voiced


def analyze_chord_progression(
    key_tonic: str,
    mode: str,
    chord_symbols: List[str],
    octave: int = 4,
) -> Dict:
    """
    Verify chord spellings, scale degrees, and Roman numerals using music21 + mingus.
    Example: analyze_chord_progression("F", "minor", ["Fm", "Db", "Ab", "Eb"])
    """
    k = key.Key(key_tonic, mode)
    analyzed = []

    for sym in chord_symbols:
        notes = mingus_chords.from_shorthand(sym)
        c = chord.Chord(voice_ascending(notes, octave))
        rn = roman.romanNumeralFromChord(c, k)
        midi_numbers = [p.midi for p in c.pitches]
        analyzed.append(
            {
                "symbol": sym,
                "roman_numeral": rn.figure,
                "function": rn.romanNumeralAlone,
                "notes": notes,
                "midi_pitches": midi_numbers,
            }
        )

    return {
        "key": f"{key_tonic} {mode}",
        "chords": analyzed,
    }


def analyze_melodic_math_lyrics(lines: List[str]) -> Dict:
    """
    Analyze syllable counts, lexical stress patterns (1=primary, 2=secondary, 0=unstressed),
    and open vs. closed vowel ratios for Max Martin 'Melodic Math' symmetry checks.
    """
    results = []
    syllable_counts = []

    for line in lines:
        clean_words = re.findall(r"[A-Za-z']+", line)
        line_syllables = 0
        stress_pattern = []
        open_count = 0
        closed_count = 0
        word_breakdown = []

        for word in clean_words:
            phones = pronouncing.phones_for_word(word.lower())
            if phones:
                p = phones[0]
                syl = pronouncing.syllable_count(p)
                stresses = pronouncing.stresses(p)
                tokens = p.split()
                for tok in tokens:
                    base = re.sub(r"[0-9]", "", tok)
                    if base in OPEN_VOWELS:
                        open_count += 1
                    elif base in CLOSED_VOWELS:
                        closed_count += 1
            else:
                vowels = re.findall(r"[aeiouy]+", word.lower())
                syl = max(1, len(vowels))
                stresses = "?" * syl

            line_syllables += syl
            stress_pattern.append(stresses)
            word_breakdown.append(
                {"word": word, "syllables": syl, "stress": stresses}
            )

        syllable_counts.append(line_syllables)
        total_vowels = open_count + closed_count
        open_ratio = round(open_count / total_vowels, 2) if total_vowels else 0.0

        results.append(
            {
                "line": line,
                "total_syllables": line_syllables,
                "stress_grid": " ".join(stress_pattern),
                "open_vowel_count": open_count,
                "closed_vowel_count": closed_count,
                "open_vowel_ratio": open_ratio,
                "words": word_breakdown,
            }
        )

    is_symmetric = len(set(syllable_counts)) == 1 and len(syllable_counts) > 1
    return {
        "line_count": len(lines),
        "syllable_sequence": syllable_counts,
        "strict_syllable_symmetry": is_symmetric,
        "lines": results,
    }


def export_chord_progression_midi(
    output_path: str,
    chord_symbols: List[str],
    bpm: int = 120,
    beats_per_chord: float = 4.0,
    octave: int = 4,
    velocity: int = 92,
) -> str:
    """
    Export a clean multi-bar chord progression .mid file ready to drag into FL Studio Piano Roll.
    """
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)

    pm = pretty_midi.PrettyMIDI(initial_tempo=bpm)
    instrument = pretty_midi.Instrument(program=0, name="Synth Chords")

    seconds_per_beat = 60.0 / bpm
    chord_duration = beats_per_chord * seconds_per_beat
    current_time = 0.0

    for sym in chord_symbols:
        notes = mingus_chords.from_shorthand(sym)
        for pitch_name in voice_ascending(notes, octave):
            midi_num = pretty_midi.note_name_to_number(pitch_name)
            note = pretty_midi.Note(
                velocity=velocity,
                pitch=midi_num,
                start=current_time,
                end=current_time + (chord_duration * 0.98),
            )
            instrument.notes.append(note)
        current_time += chord_duration

    pm.instruments.append(instrument)
    pm.write(str(out))
    return str(out)


def export_melody_midi(
    output_path: str,
    notes_with_beats: List[Tuple[str, float, float, int]],
    bpm: int = 120,
) -> str:
    """
    Export a topline melody or bassline .mid file.
    Each tuple: (note_name_with_octave, start_beat, duration_beats, velocity)
    Example: [("C5", 0.0, 0.5, 100), ("D5", 0.5, 0.5, 95), ("E5", 1.0, 1.0, 110)]
    """
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)

    pm = pretty_midi.PrettyMIDI(initial_tempo=bpm)
    instrument = pretty_midi.Instrument(program=80, name="Topline Lead")
    seconds_per_beat = 60.0 / bpm

    for note_name, start_beat, dur_beats, vel in notes_with_beats:
        midi_num = pretty_midi.note_name_to_number(note_name)
        start_sec = start_beat * seconds_per_beat
        end_sec = (start_beat + dur_beats) * seconds_per_beat
        instrument.notes.append(
            pretty_midi.Note(
                velocity=vel,
                pitch=midi_num,
                start=start_sec,
                end=end_sec,
            )
        )

    pm.instruments.append(instrument)
    pm.write(str(out))
    return str(out)


def export_pop_drum_groove_midi(
    output_path: str,
    bpm: int = 120,
    bars: int = 4,
    sixteenth_swing: float = 0.0,
) -> str:
    """
    Generate a punchy Max Martin / Shellback 4-on-the-floor pop drum pattern using mido
    (GM MIDI map: 36=Kick, 38=Snare, 42=Closed Hat, 46=Open Hat).
    """
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)

    ticks_per_beat = 480
    sixteenth = ticks_per_beat // 4
    swing_offset = int(sixteenth * max(0.0, min(0.35, sixteenth_swing)))

    mid = MidiFile(ticks_per_beat=ticks_per_beat)
    track = MidiTrack()
    mid.tracks.append(track)
    track.append(MetaMessage("set_tempo", tempo=mido.bpm2tempo(bpm), time=0))

    events = []
    total_sixteenths = bars * 16

    for step in range(total_sixteenths):
        tick = step * sixteenth
        if step % 2 == 1:
            tick += swing_offset

        if step % 4 == 0:
            events.append((tick, "note_on", 36, 118))
            events.append((tick + sixteenth, "note_off", 36, 0))

        if step % 8 == 4:
            events.append((tick, "note_on", 38, 115))
            events.append((tick + sixteenth, "note_off", 38, 0))

        hat_vel = 96 if step % 4 == 2 else (78 if step % 2 == 0 else 62)
        events.append((tick, "note_on", 42, hat_vel))
        events.append((tick + (sixteenth // 2), "note_off", 42, 0))

        if step % 32 == 30:
            events.append((tick, "note_on", 46, 95))
            events.append((tick + sixteenth * 2, "note_off", 46, 0))

    events.sort(key=lambda e: (e[0], 0 if e[1] == "note_off" else 1))

    last_tick = 0
    for tick, msg_type, note, vel in events:
        delta = max(0, tick - last_tick)
        track.append(Message(msg_type, note=note, velocity=vel, time=delta))
        last_tick = tick

    mid.save(str(out))
    return str(out)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Music Theory & MIDI Helper for Mintlify Course"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_chords = sub.add_parser(
        "chords", help="Analyze chord progression and optionally export MIDI"
    )
    p_chords.add_argument("--tonic", required=True, help="Key tonic, e.g. C, F, G#")
    p_chords.add_argument("--mode", default="minor", choices=["major", "minor"])
    p_chords.add_argument(
        "--progression", nargs="+", required=True, help="Chord symbols, e.g. Fm Db Ab Eb"
    )
    p_chords.add_argument("--bpm", type=int, default=120)
    p_chords.add_argument("--midi-out", default=None, help="Optional .mid output path")

    p_lyrics = sub.add_parser(
        "lyrics", help="Analyze syllable symmetry and open vowels"
    )
    p_lyrics.add_argument("--lines", nargs="+", required=True, help="Lyric lines to compare")

    p_drums = sub.add_parser(
        "drums", help="Export a 4-on-the-floor pop drum groove MIDI"
    )
    p_drums.add_argument("--bpm", type=int, default=120)
    p_drums.add_argument("--bars", type=int, default=4)
    p_drums.add_argument("--swing", type=float, default=0.08)
    p_drums.add_argument("--midi-out", required=True)

    args = parser.parse_args()

    if args.command == "chords":
        res = analyze_chord_progression(args.tonic, args.mode, args.progression)
        if args.midi_out:
            res["midi_file"] = export_chord_progression_midi(
                args.midi_out, args.progression, bpm=args.bpm
            )
        print(json.dumps(res, indent=2))

    elif args.command == "lyrics":
        res = analyze_melodic_math_lyrics(args.lines)
        print(json.dumps(res, indent=2))

    elif args.command == "drums":
        path = export_pop_drum_groove_midi(
            args.midi_out, bpm=args.bpm, bars=args.bars, sixteenth_swing=args.swing
        )
        print(json.dumps({"midi_file": path, "bpm": args.bpm, "bars": args.bars}, indent=2))


if __name__ == "__main__":
    main()
