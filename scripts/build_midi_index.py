"""Generate reference/midi-library-index.mdx from the .mid files and lesson links."""
import re, math, sys
from pathlib import Path
import mido
ROOT=Path(__file__).resolve().parent.parent; MID=ROOT/"public/midi"
RAW="https://raw.githubusercontent.com/Leverage-Workshop/melodic-math/main/public/midi/"  # Mintlify does not serve .mid files
MODS=[("curriculum","Setup"),("songwriting","Module 1: Songwriting"),("lyrics","Module 2: Lyrics"),("architecture","Module 3: Architecture"),("fl-studio","Modules 4 to 7: FL Studio"),("capstone","Capstone")]
OUT=ROOT/"reference/midi-library-index.mdx"
D={ # slug: {suffix: (description, pitched)}
"setup-and-workflow":{"":"Import test melody"},
"melodic-math-rules":{"":"Lab melody: verse, pre-chorus, chorus","chords":"Chords for the lab melody"},
"syllable-symmetry-and-cadence":{"":"Lab melody: two matched pairs and a break","chords":"Chords for the lab melody","ear-test":"Ear test melody"},
"rhythmic-motifs-and-hooks":{"":"Lab melody: one cell, five treatments","chords":"Chords for the lab melody"},
"range-escalation-and-lift":{"":"Lab melody: four sections, four ceilings","chords":"Chords for the lab melody"},
"vowel-openness-and-singability":{"":"Chord loop","topline":"Melody with two long notes"},
"consonant-percussion":{"":"Drum loop*","topline":"One rhythm for both consonant kits"},
"phonetic-rhymes-and-prosody":{"":"Chord loop","stress-off":"Setting A: line starts on beat 1","stress-on":"Setting B: line starts an eighth note early"},
"hook-title-placement":{"":"8-bar chord bed","12-bars":"12-bar chord bed","first":"Version A: title first","last":"Version B: title last","post":"Version C: title in a post-chorus"},
"diatonic-loops-and-bass-movement":{"":"Chords with all four bass lines in turn","chords":"Chord loop","bass-roots":"Bass: roots","bass-stepwise":"Bass: inversions, moving by step","bass-pedal":"Bass: tonic pedal","tonic-first":"Bass for the loop started on I"},
"the-pre-chorus-tension-engine":{"backing":"Chords, bass and drums","rise":"Melody A: longer notes, rising peaks","repeat":"Melody B: repeat, then compress"},
"post-chorus-and-drop-hooks":{"chords":"Chord loop","chant":"Chant and bass","chant-drums":"Drums for the chant*","riff":"Riff and bass","riff-drums":"Drums for the riff*","drop":"Chop and bass","drop-drums":"Half-time drums for the drop*"},
"case-studies-shellback-martin-kotecha":{"full":"Full arrangement: topline, chords, bass, drums","topline":"Topline only"},
"template-routing-and-busses":{"":"Roll call: one part per template track, for testing the routing"},
"energy-curve-and-8-bar-rules":{"":"Chorus hook","parts":"All parts, one 8-bar block","arranged":"Finished 72-bar arrangement"},
"tempo-groove-and-swing":{"":"Riff, straight then swung","straight":"Loop, straight","swung":"Loop, swung","template":"Groove template for the Quantizer*","half-time-170":"Half-time drums, written at 170*","half-time-85":"The same drums, written at 85*","full-time-170":"Full-time drums*","ear-test":"Ear test drums*"},
"punchy-pop-drum-layering":{"":"Full drum pattern: 4 bars verse, 4 bars chorus*","kick":"Kick only*","snare":"Snare only*","clap":"Clap only*","ear-test":"Ear test drums*"},
"shellback-bass-programming":{"":"Bassline in four stages","sub":"Sub layer","mid":"Mid layer","ear-test":"Ear test bass"},
"sidechain-and-transient-shaping":{"chords":"Whole-note chords","bass":"Whole-note bass","drums":"Four-on-the-floor drums*","halftime-drums":"Half-time drums*","trigger":"Quarter-note sidechain trigger*"},
"funk-guitars-and-muted-chugs":{"funk-grid":"Funk strum, straight on the grid","funk":"Funk strum, finished","chug-grid":"Chug, straight on the grid","chug-left":"Chug, left take","chug-right":"Chug, right take","ear-test":"Ear test guitar"},
"supersaws-plucks-and-arps":{"chords":"Held chords for the supersaw","bass":"Bass","pluck":"Pluck part","arp":"Two-octave arp","ear-test":"Ear test arp"},
"transitions-risers-and-ear-candy":{"":"Lead","chords":"Chords","drums":"Drums with two different endings*","ear-test":"Ear test drums*"},
"vocal-comping-tuning-and-timing":{"":"Lead vocal guide","chords":"Chords","ear-test":"Ear test: lead with a click"},
"vocal-stacking-doubles-and-harmonies":{"":"Lead, high, low, octave and chords together","high":"High harmony","low":"Low harmony","octave":"Octave-down part","ear-test":"Ear test: lead and harmony"},
"vocal-chain-and-master-bus-polish":{"":"Backing guide: vocals, chords, bass, drums"},
"track-blueprint-and-brief":{"":"Kick the Door Down: all 15 parts on named tracks","chords":"Chord guide","bass":"Sub and mid bass","drums":"All drums on one track*","topline":"Lead vocal guide","hook":"Guitar riff"},
}
def key_of(txt):
    for k in re.findall(r"^K:\s*([A-G][#b]?m?)\b(?!.*perc)",txt,re.M):
        n=k[0]+{"#":"♯","b":"♭"}.get(k[1:2],""); return n+(" minor" if k.endswith("m") else " major")
def stats(f):
    m=mido.MidiFile(f); end=0; bpm=set()
    for t in m.tracks:
        a=0
        for x in t:
            a+=x.time
            if x.type in("note_on","note_off"): end=max(end,a)
            if x.type=="set_tempo": bpm.add(round(mido.tempo2bpm(x.tempo),1))
    assert len(bpm)==1,(f,bpm)
    b=bpm.pop(); return (int(b) if b==int(b) else b), math.ceil(end/m.ticks_per_beat/4-1e-6)
pages={p:p.read_text() for d in ("curriculum","songwriting","lyrics","architecture","fl-studio","capstone") for p in sorted((ROOT/d).glob("*.mdx"))}
pages[ROOT/"index.mdx"]=(ROOT/"index.mdx").read_text()
link={}
for p,t in pages.items():
    for u in re.findall(r"\("+re.escape(RAW)+r"([^)#\s]+\.mid)\)",t): link.setdefault(u,[]).append(p)
files={str(f.relative_to(MID)):f for f in MID.rglob("*.mid")}
order=re.findall(r'"((?:%s)/[^"]+)"'%"|".join(m for m,_ in MODS),(ROOT/"docs.json").read_text())
title=lambda p: re.search(r'^title:\s*"?(.*?)"?$',p.read_text(),re.M).group(1)
unl=sorted(set(files)-set(link)); miss=sorted(set(link)-set(files))
body=[]; n=0
for mod,name in MODS:
    body+=[f"## {name}",""]
    body+=["| Download | What it is | Key | BPM | Bars | Lesson |","| --- | --- | --- | --- | --- | --- |"]
    for pg in [o for o in order if o.startswith(mod+"/")]:
        slug=pg.split("/")[1]
        for suf,desc in D.get(slug,{}).items():
            r=f"{mod}/{slug}{'-'+suf if suf else ''}.mid"; f=files.pop(r); bpm,bars=stats(f)
            page=ROOT/(pg+".mdx"); txt=page.read_text()
            drum=desc.endswith("*"); k="None" if drum else key_of(txt) or "Not given"
            if slug.startswith("case-studies"): k="A major, verse on F♯ minor"
            if slug=="vocal-chain-and-master-bus-polish": k=key_of((ROOT/"fl-studio/vocal-comping-tuning-and-timing.mdx").read_text())  # lesson reuses that lead
            users=[page]+[q for q in link.get(r,[]) if q!=page]
            les=", ".join(f"[{title(q)}](/{q.relative_to(ROOT).with_suffix('')})" for q in users)
            body.append(f"| [{slug}{'-'+suf if suf else ''}]({RAW}{r}) | {desc.rstrip('*')} | {k} | {bpm} | {bars} | {les} |"); n+=1
    body.append("")
assert not files,("undescribed",files)
head=f'''---
title: "MIDI library index"
description: "Every downloadable MIDI file in the course, with its key, tempo, length and lesson."
icon: "library"
mode: "wide"
---

All {n} files, grouped by module and in lesson order. Everything here was written for this course. None of it is taken from a released song.

- **Set the tempo yourself.** Type the BPM from the table into FL Studio before you import.
- **Key** is the key of the lesson. **None** means drums or a trigger, so there is nothing to transpose. **Not given** means the lesson does not name one, because the file only tests routing.
- **Bars** are rounded up to whole bars of 4/4.
- **To import one part:** click the Piano roll, then press Ctrl+M (Cmd+M on macOS). For files with several tracks, drag the file onto the FL Studio desktop. Both ways are in [Setup and workflow](/curriculum/setup-and-workflow).

'''
OUT.write_text(head+"\n".join(body).rstrip()+"\n")
print(n,"files; unlinked:",unl,"missing:",miss)
