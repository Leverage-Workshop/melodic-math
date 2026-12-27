#!/usr/bin/env node
/**
 * Render Excalidraw element skeletons to an image, isolated from the shared MCP canvas,
 * so several agents can draw at the same time without overwriting each other.
 *
 * Usage: node scripts/render_excalidraw.mjs diagram.json public/images/<module>/<name>.png
 *
 * Input: a JSON array (or {"elements": [...]}) in Excalidraw's "skeleton" format:
 *   {"type":"rectangle","id":"a","x":0,"y":0,"width":160,"height":80,
 *    "backgroundColor":"#a5d8ff","strokeColor":"#1971c2","label":{"text":"Kick","fontSize":18}}
 *   {"type":"text","x":0,"y":-60,"text":"Title","fontSize":24}
 *   {"type":"arrow","x":160,"y":40,"width":100,"height":0,"start":{"id":"a"},"end":{"id":"b"}}
 * Writes the image plus an editable <name>.excalidraw file next to it.
 */
import { existsSync, readdirSync } from "node:fs";
import { mkdir, readFile, writeFile } from "node:fs/promises";
import { homedir } from "node:os";
import path from "node:path";
import { chromium } from "playwright-core";

const EXCALIDRAW = "https://esm.sh/@excalidraw/excalidraw@0.18.1?bundle&deps=react@19.0.0,react-dom@19.0.0";
const SCALE = 2;
const PADDING = 32;

const findBrowser = () => {
  const bundled = chromium.executablePath();
  if (existsSync(bundled)) return bundled;
  const root = path.join(homedir(), ".cache/ms-playwright");
  const builds = existsSync(root)
    ? readdirSync(root).filter((name) => /^chromium-\d+$/.test(name)).sort()
    : [];
  const found = builds
    .flatMap((name) => ["chrome-linux64/chrome", "chrome-linux/chrome"].map((bin) => path.join(root, name, bin)))
    .filter((file) => existsSync(file))
    .at(-1);
  if (!found) throw new Error("No Chromium found. Run: npx playwright install chromium");
  return found;
};

const exportInPage = async ({ url, skeleton, format, scale, padding }) => {
  const lib = await import(url);
  const elements = lib.convertToExcalidrawElements(skeleton, { regenerateIds: false });
  const appState = { exportBackground: true, viewBackgroundColor: "#ffffff" };
  const scene = lib.serializeAsJSON(elements, appState, {}, "local");
  const common = { elements, appState, files: {}, exportPadding: padding };
  if (format === "svg") {
    const svg = await lib.exportToSvg(common);
    return { scene, svg: svg.outerHTML };
  }
  const blob = await lib.exportToBlob({
    ...common,
    mimeType: "image/png",
    getDimensions: (width, height) => ({ width: width * scale, height: height * scale, scale }),
  });
  const bytes = new Uint8Array(await blob.arrayBuffer());
  let binary = "";
  for (let i = 0; i < bytes.length; i += 8192) binary += String.fromCharCode(...bytes.subarray(i, i + 8192));
  return { scene, png: btoa(binary) };
};

const main = async () => {
  const [input, output] = process.argv.slice(2);
  const format = path.extname(output ?? "").slice(1);
  if (!input || !["png", "svg"].includes(format)) {
    throw new Error("Usage: render_excalidraw.mjs <elements.json> <output.png|output.svg>");
  }
  const parsed = JSON.parse(await readFile(input, "utf8"));
  const skeleton = Array.isArray(parsed) ? parsed : parsed.elements;
  if (!Array.isArray(skeleton) || skeleton.length === 0) throw new Error("Input has no elements");

  const browser = await chromium.launch({ executablePath: findBrowser() });
  try {
    const page = await browser.newPage();
    // Module imports need a real origin; about:blank has none.
    await page.route("http://render.local/", (route) =>
      route.fulfill({ contentType: "text/html", body: "<!doctype html><body></body>" }),
    );
    await page.goto("http://render.local/");
    const result = await page.evaluate(exportInPage, {
      url: EXCALIDRAW, skeleton, format, scale: SCALE, padding: PADDING,
    });
    await mkdir(path.dirname(output), { recursive: true });
    await writeFile(output, result.svg ?? Buffer.from(result.png, "base64"));
    await writeFile(output.replace(/\.(png|svg)$/, ".excalidraw"), result.scene);
    process.stdout.write(`${output}\n`);
  } finally {
    await browser.close();
  }
};

main().catch((error) => {
  process.stderr.write(`render_excalidraw failed: ${error.message}\n`);
  process.exitCode = 1;
});
