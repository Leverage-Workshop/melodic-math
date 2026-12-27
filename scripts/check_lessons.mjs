#!/usr/bin/env node
/**
 * Check lesson files against the course standards.
 * Usage: node scripts/check_lessons.mjs [--pitches] <file.mdx> [...]
 *   --pitches  also print the MIDI pitches of each SheetMusicPlayer tune, to compare with its .mid file
 */
import { existsSync, readFileSync } from "node:fs";
import abcjs from "abcjs";

const SECTIONS = ["Learning Objectives", 'Core Concept & The "Why"', "Hit Song Breakdown", "Hands-On Lab", "Self-Check & Ear Training"];
const FREEFORM = [/^index\.mdx$/, /^reference\//, /^curriculum\//];
const EPSILON = 1e-4;
// Mintlify does not serve .mid files, so lessons link to the copies on GitHub.
const RAW_BASE = "https://raw.githubusercontent.com/Leverage-Workshop/melodic-math/main/";

const sectionBody = (text, name) => (text.split(`## ${name}\n`)[1] ?? "").split(/\n## /)[0];

const checkStructure = (file, text) => {
  const problems = ["title", "description", "icon"]
    .filter((key) => !new RegExp(`^---\\n[\\s\\S]*?^${key}: *\\S[\\s\\S]*?^---`, "m").test(text))
    .map((key) => `missing frontmatter: ${key}`);
  if (/^In progress\.$/m.test(text)) problems.push("placeholder text remains");
  if (FREEFORM.some((pattern) => pattern.test(file))) return problems;
  const headings = [...text.matchAll(/^## (.+)$/gm)].map((match) => match[1].trim());
  if (headings.join("|") !== SECTIONS.join("|")) problems.push(`h2 headings are: ${headings.join(" | ")}`);
  const objectives = (sectionBody(text, SECTIONS[0]).match(/^[-*] /gm) ?? []).length;
  if (objectives !== 3) problems.push(`${objectives} learning objectives, expected 3`);
  if (!sectionBody(text, SECTIONS[3]).includes("<Steps>")) problems.push("Hands-On Lab has no <Steps>");
  const questions = (sectionBody(text, SECTIONS[4]).match(/<Accordion /g) ?? []).length;
  if (questions < 2 || questions > 3) problems.push(`${questions} self-check questions, expected 2-3`);
  return problems;
};

const checkLinks = (text) => {
  const targets = [...text.replaceAll(`](${RAW_BASE}`, "](/raw:").matchAll(/\]\((\/[^)\s#]*)|(?:href|src)="(\/[^"#]*)/g)].map((match) => match[1] ?? match[2]);
  return [...new Set(targets)].flatMap((target) => {
    if (target.startsWith("/raw:")) {
      const file = target.slice("/raw:".length);
      return existsSync(file) ? [] : [`GitHub link to a missing file: ${file}`];
    }
    if (target.endsWith(".mid")) return [`link .mid files as ${RAW_BASE}public/midi/..., not ${target}`];
    if (/^\/(images|midi|audio)\//.test(target)) return [`use /public${target}, not ${target}`];
    const path = target.slice(1) || "index";
    return existsSync(path) || existsSync(`${path}.mdx`) ? [] : [`target does not exist: ${target}`];
  });
};

const checkBars = (tune, label) => {
  const { num, den } = tune.getMeterFraction();
  const barLength = num / den;
  const voices = new Map();
  for (const line of tune.lines) {
    (line.staff ?? []).forEach((staff, s) => staff.voices.forEach((voice, v) => {
      const key = `${s}.${v}`;
      voices.set(key, [...(voices.get(key) ?? []), ...voice]);
    }));
  }
  return [...voices].flatMap(([key, elements]) => {
    const bars = [0];
    let triplet = 1;
    for (const element of elements) {
      if (element.startTriplet) triplet = element.tripletMultiplier ?? 1;
      if (element.el_type === "bar") bars.push(0);
      else if (element.duration && !element.grace) bars[bars.length - 1] += element.duration * triplet;
      if (element.endTriplet) triplet = 1;
    }
    const filled = bars.filter((length) => length > 0);
    return filled.flatMap((length, index) =>
      Math.abs(length - barLength) < EPSILON || (index === 0 && length < barLength)
        ? [] : [`${label} voice ${key} bar ${index + 1} lasts ${length} of a whole note, meter needs ${barLength}`]);
  });
};

const checkNotation = (text, printPitches) => {
  const tunes = [...text.matchAll(/abc=\{`([\s\S]*?)`\}/g)].map((match) => match[1].trim());
  return tunes.flatMap((abc, index) => {
    const label = `tune ${index + 1}`;
    const [tune] = abcjs.parseOnly(abc);
    if (tune.warnings) return tune.warnings.map((warning) => `${label}: ${warning.replace(/<[^>]+>/g, "")}`);
    if (printPitches) {
      tune.setUpAudio().tracks.forEach((track, t) => {
        const pitches = track.filter((event) => event.cmd === "note").map((event) => event.pitch);
        process.stdout.write(`  ${label} track ${t}: ${pitches.join(" ")}\n`);
      });
    }
    return checkBars(tune, label);
  });
};

const args = process.argv.slice(2);
const printPitches = args.includes("--pitches");
const files = args.filter((arg) => arg !== "--pitches").map((file) => file.replace(/^\.\//, ""));
let failures = 0;
for (const file of files) {
  const text = readFileSync(file, "utf8");
  process.stdout.write(`${file}\n`);
  const problems = [...checkStructure(file, text), ...checkLinks(text), ...checkNotation(text, printPitches)];
  problems.forEach((problem) => process.stdout.write(`  ✗ ${problem}\n`));
  failures += problems.length;
}
process.stdout.write(failures ? `${failures} problem(s)\n` : "All checks passed\n");
process.exitCode = failures ? 1 : 0;
