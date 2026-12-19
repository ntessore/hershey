"""Serve a live glyph browser for Hershey INI files using the standard library."""

import argparse
import json
import unicodedata
from ast import literal_eval, parse
from configparser import ConfigParser, Error
from hashlib import sha256
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import StringIO
from math import isfinite
from pathlib import Path

from glyph_data import split_glyph_definition


def coordinate_pair(value):
    return (
        isinstance(value, (tuple, list))
        and len(value) == 2
        and all(type(number) in (int, float) and isfinite(number) for number in value)
    )


def parse_glyph(definition):
    bounds, lines, anchors = split_glyph_definition(definition)
    if not coordinate_pair(bounds) or bounds[0] > bounds[1]:
        raise ValueError("expected two finite bounds in left-to-right order")

    strokes = []
    for index, line in enumerate(lines, 1):
        expression = parse(line.lstrip(" \t"), mode="eval").body
        stroke = literal_eval(expression)
        flags = ""
        first_point = 0
        if isinstance(stroke, (list, tuple)) and stroke and isinstance(stroke[0], str):
            flags, *stroke = stroke
            first_point = 1
        if not isinstance(stroke, (list, tuple)) or not stroke or not all(
            map(coordinate_pair, stroke)
        ):
            raise ValueError(f"stroke {index} must contain finite (x, y) points")
        source = line.lstrip(" \t").encode()
        prefix = line[:len(line) - len(line.lstrip(" \t"))]
        parts = [prefix]
        end = 0
        for point in expression.elts[first_point:]:
            parts[-1] += source[end:point.col_offset].decode()
            end = point.end_col_offset
            parts.extend([source[point.col_offset:end].decode(), ""])
        parts[-1] += source[end:].decode()
        strokes.append({"points": stroke, "fill": "f" in flags, "source": parts})
    return {"bounds": bounds, "strokes": strokes, "anchors": anchors}


def read_font(content, filename):
    config = ConfigParser(interpolation=None)
    config.optionxform = str
    config.read_string(content.decode("utf-8-sig"), source=filename)

    glyphs = {}
    for section in config.sections():
        definitions = config[section]
        if section not in ("glyphs", "contributed-glyphs") and not (
            definitions and all(name.partition("-")[0].isdigit() for name in definitions)
        ):
            continue
        for name, definition in definitions.items():
            glyph = glyphs[name] = {
                "id": name,
                "section": section,
                "names": [],
                "characters": [],
            }
            try:
                glyph.update(parse_glyph(definition))
            except (OverflowError, SyntaxError, ValueError) as exc:
                glyph["error"] = str(exc)

    def add_name(name, glyph_id, encoded=False):
        glyph = glyphs.get(glyph_id)
        if glyph is None:
            return
        if name != glyph_id and name not in glyph["names"]:
            glyph["names"].append(name)
        if encoded:
            try:
                character = unicodedata.lookup(name)
            except KeyError:
                return
            if len(character) == 1 and character not in glyph["characters"]:
                glyph["characters"].append(character)
            return character if len(character) == 1 else None

    charmap = []
    if "charmap" in config:
        for name, glyph_id in config["charmap"].items():
            character = add_name(name, glyph_id, encoded=True)
            charmap.append({"name": name, "id": glyph_id, "character": character})
    if "characters" in config:
        for name in config["characters"]:
            add_name(name, name, encoded=True)
    if "unencoded" in config:
        for name, glyph_id in config["unencoded"].items():
            add_name(name, glyph_id)
    for section in config:
        if section.startswith("feature."):
            tag = section.removeprefix("feature.")
            for name, glyph_id in config[section].items():
                if name not in ("name", "type"):
                    add_name(f"{name}.{tag}", glyph_id)

    weights = {}
    if "weights" in config:
        for name in config["weights"]:
            width = config["weights"].getfloat(name)
            if not isfinite(width) or width <= 0:
                raise ValueError(f"weight {name!r} must have a finite, positive width")
            weights[name] = width
    if not weights:
        weights["Regular"] = 1.0
    em = config.getfloat("metrics", "em", fallback=32)
    if not isfinite(em) or em <= 0:
        raise ValueError("em must be finite and positive")

    return {
        "family": config.get("meta", "family", fallback=filename),
        "weights": weights,
        "em": em,
        "charmap": charmap,
        "glyphs": list(glyphs.values()),
    }


def snapshot(paths):
    try:
        revision = sha256()
        config = ConfigParser(interpolation=None)
        config.optionxform = str
        for path in paths:
            content = path.read_bytes()
            revision.update(sha256(content).digest())
            config.read_string(content.decode("utf-8-sig"), source=str(path))
        merged = StringIO()
        config.write(merged)
        content = merged.getvalue().encode()
    except (Error, OSError, ValueError) as exc:
        error = str(exc)
        return f"error:{error}", None, error
    revision.update(content)
    return revision.hexdigest(), content, None


def serve(paths, port):
    filenames = ", ".join(path.name for path in paths)
    root = Path(__file__).resolve().parents[1]
    use_catalog = any(path.parent == root / "fonts" for path in paths)

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/":
                self.send_content("text/html", PAGE.encode())
                return
            if self.path not in ("/data", "/revision"):
                self.send_error(404)
                return
            sources = sorted((root / "glyphs").glob("*.ini")) if use_catalog else []
            revision, content, error = snapshot([p for p in sources if p not in paths] + paths)
            response = {"revision": revision}
            if self.path == "/data":
                response["filename"] = filenames
                if content is not None:
                    try:
                        response.update(read_font(content, filenames))
                    except (Error, ValueError) as exc:
                        error = str(exc)
                if error:
                    response["error"] = error
            self.send_content("application/json", json.dumps(response).encode())

        def send_content(self, content_type, content):
            self.send_response(200)
            self.send_header("Content-Type", f"{content_type}; charset=utf-8")
            self.send_header("Content-Length", str(len(content)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(content)

        def log_request(self, code="-", size="-"):
            pass

    with ThreadingHTTPServer(("127.0.0.1", port), Handler) as server:
        print(f"Open http://127.0.0.1:{server.server_port}/", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


PAGE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Hershey glyph browser</title>
<style>
:root {
  color-scheme: light;
  font: 15px/1.45 system-ui, sans-serif;
  color: #222a27;
  background: #f5f6f2;
  --line: #dce1d9;
  --muted: #57635c;
  --accent: #245d47;
  --paper: #fff;
  --tint: #e8f0e9;
}
* { box-sizing: border-box; }
body { margin: 0; }
header {
  min-height: 84px;
  padding: 15px clamp(18px, 4vw, 52px);
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  border-bottom: 1px solid var(--line);
  background: var(--paper);
}
h1, h2, h3, p, figure { margin: 0; }
h1 { font: 500 clamp(25px, 3vw, 34px)/1.1 Georgia, serif; }
h2 { font-size: 1.25rem; overflow-wrap: anywhere; }
h3 { font-size: .85rem; }
small, .muted, figcaption { color: var(--muted); }
.controls { display: flex; align-items: center; gap: 9px; }
input, select, button { font: inherit; color: inherit; }
input, select {
  border: 1px solid #bdc8be;
  border-radius: 6px;
  background: var(--paper);
  padding: 7px 10px;
}
input { width: 100%; }
button { cursor: pointer; }
:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
main { display: grid; grid-template-columns: minmax(285px, 5fr) minmax(0, 7fr); }
.catalog, #inspector { padding: clamp(16px, 3vw, 36px); min-width: 0; }
.catalog { border-right: 1px solid var(--line); }
.search { display: grid; gap: 6px; margin-bottom: 16px; }
#count { margin-bottom: 8px; }
.glyph-group + .glyph-group { margin-top: 8px; }
.glyph-group summary { cursor: pointer; padding: 6px 0; font-weight: 600; }
.glyph-group .tiles { margin-bottom: 12px; }
.tiles {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(max(92px, calc((100% - 32px) / 5)), 1fr));
  gap: 8px;
}
.tile {
  display: flex;
  flex-direction: column;
  align-items: center;
  min-width: 0;
  padding: 6px;
  border: 1px solid var(--line);
  border-radius: 6px;
  background: var(--paper);
}
.tile:hover, .tile[aria-pressed=true], .stroke:has(.stroke-toggle[aria-pressed=true]) { background: var(--tint); }
.tile[aria-pressed=true], .stroke:has(.stroke-toggle[aria-pressed=true]) { border-color: var(--accent); }
.drawing { display: block; overflow: auto; }
.drawing svg { display: block; height: auto; margin-inline: auto; }
.stroke-node { cursor: pointer; pointer-events: all; }
.stroke-node:hover, .stroke-node:focus-visible { stroke-width: .4; }
.tile .drawing { width: 100%; height: 88px; }
.tile-label { width: 100%; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-size: .72rem; }
#inspector { position: sticky; top: 0; align-self: start; max-height: 100vh; overflow: auto; scrollbar-gutter: stable; }
#inspector > * + * { margin-top: 13px; }
#inspector #node-selection:empty { margin-top: 0; }
#views {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
}
figure { border: 1px solid var(--line); border-radius: 6px; background: var(--paper); }
figcaption { padding: 8px 12px; border-bottom: 1px solid var(--line); font-size: .83rem; }
#strokes { list-style: none; padding: 0; margin-bottom: 0; display: grid; gap: 5px; }
.stroke {
  cursor: pointer;
  text-align: left;
  width: 100%;
  padding: 7px 9px;
  background: var(--paper);
  border: 1px solid var(--line);
  border-radius: 5px;
  display: grid;
  grid-template-columns: auto minmax(0, 1fr);
  gap: 10px;
}
.stroke code { overflow-wrap: anywhere; }
.stroke-toggle, .source-node {
  font: inherit;
  padding: 0;
  border: 0;
  background: transparent;
}
.stroke-toggle { align-self: start; }
.stroke-toggle:hover, .source-node:hover { text-decoration: underline; }
.source-node[aria-pressed=true] { color: #803908; font-weight: bold; }
#notice { margin: 1.5rem clamp(18px, 4vw, 52px); white-space: pre-wrap; }
[hidden] { display: none !important; }
@media (max-width: 740px) {
  main { grid-template-columns: minmax(0, 1fr); }
  .catalog { border: 0; border-bottom: 1px solid var(--line); }
  #grid { max-height: 34vh; overflow: auto; padding: 3px; }
  #inspector { position: static; max-height: none; scrollbar-gutter: auto; }
  .controls { flex-direction: column; gap: 2px; }
}
</style>
</head>
<body>
<header>
  <div>
    <h1 id="family">Hershey glyph browser</h1>
    <small id="file"></small>
  </div>
  <label class="controls" id="weight-control" hidden>
    Weight <select id="weight"></select>
  </label>
</header>
<p id="notice" role="status">Reading glyphs…</p>
<main id="browser" hidden>
  <section class="catalog" aria-label="Glyph catalog">
    <label class="search">
      Search groups and glyphs
      <input id="search" type="search" placeholder="Group, name, ID, or character" autocomplete="off">
    </label>
    <p id="count" class="muted" role="status"></p>
    <div id="grid"></div>
  </section>
  <section id="inspector" aria-label="Glyph inspector"></section>
</main>
<script>
const byId = id => document.getElementById(id);
const search = byId("search");
const weight = byId("weight");
const grid = byId("grid");
const inspector = byId("inspector");
const notice = byId("notice");
const state = new URLSearchParams(location.hash.slice(1));
let selected = state.get("glyph");
let activeStroke = null;
let activeNode = null;
let font;
let glyphs;
let matches;
let catalog;
const openSections = new Set();
const cellWidth = 34;
const cellHeight = 44;

function element(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  return node;
}

function remember() {
  for (const [key, value] of Object.entries({glyph: selected, q: search.value, weight: weight.value})) {
    if (value) state.set(key, value);
    else state.delete(key);
  }
  history.replaceState(null, "", "#" + state.toString());
}

function drawingSize(glyph, padding) {
  let halfWidth = Math.max(...glyph.bounds.map(Math.abs));
  let halfHeight = 0;
  for (const {points} of glyph.strokes) {
    for (const [x, y] of points) {
      halfWidth = Math.max(halfWidth, Math.abs(x));
      halfHeight = Math.max(halfHeight, Math.abs(y));
    }
  }
  return [
    Math.max(cellWidth / 2, Math.ceil(halfWidth + padding)),
    Math.max(cellHeight / 2, Math.ceil(halfHeight + padding)),
  ];
}

function guides(halfWidth, halfHeight, bounds) {
  const ticks = [];
  for (let x = Math.max(1 - halfWidth, -100); x < halfWidth && x <= 100; x++) {
    const length = x % 10 === 0 ? 1.5 : .55;
    ticks.push(`M ${x} ${-halfHeight + .5} v ${length} M ${x} ${halfHeight - .5} v ${-length}`);
  }
  for (let y = Math.max(1 - halfHeight, -100); y < halfHeight && y <= 100; y++) {
    const length = y % 10 === 0 ? 1.5 : .55;
    ticks.push(`M ${-halfWidth + .5} ${y} h ${length} M ${halfWidth - .5} ${y} h ${-length}`);
  }
  return `<g fill="none" stroke="#a4aaa7" stroke-width=".3">
    <rect x="${.5 - halfWidth}" y="${.5 - halfHeight}" width="${2 * halfWidth - 1}"
      height="${2 * halfHeight - 1}" stroke="#dce1d9"/>
    <path d="${ticks.join(" ")}"/>
    <path d="${bounds.map(x => `M ${x} -5 v 10`).join(" ")}" stroke="#858d89"/>
  </g>`;
}

function closesStroke(points) {
  const [x, y] = points[0];
  const [lastX, lastY] = points.at(-1);
  return lastX === x && lastY === y && points.some(([px, py]) => px !== x || py !== y);
}

function drawing(glyph, diagram = false, tile = false) {
  const [halfWidth, halfHeight] = glyph.drawingSize;
  const width = 2 * halfWidth;
  const height = 2 * halfHeight;
  const cssWidth = tile ? `${width * 2}px` :
    `min(${100 * width / cellWidth}%, ${300 * width / cellHeight}px)`;
  const nodeRadius = .5;
  const ink = font.weights[weight.value];
  const paths = [];
  const nodes = [];
  let nodeHighlight = "";
  for (const [index, {points, fill}] of glyph.strokes.entries()) {
    const [x, y] = points[0];
    const samePoint = ([px, py]) => px === x && py === y;
    const dot = points.every(samePoint);
    const closed = closesStroke(points);
    const color = diagram ? "#245d47" : "#222a27";
    const opacity = diagram && activeStroke !== null && index !== activeStroke ? .23 : 1;
    if (dot && !diagram) {
      paths.push(`<circle cx="${x}" cy="${y}" r="${ink / 2}" fill="${color}"/>`);
    } else if (!dot) {
      const rest = points.slice(1, closed ? -1 : undefined);
      const commands = `M ${x} ${y}` + rest.map(([px, py]) => ` L ${px} ${py}`).join("") + (closed ? " Z" : "");
      paths.push(`<path d="${commands}" stroke="${color}" opacity="${opacity}"
        stroke-width="${diagram ? nodeRadius * .7 : ink}" fill="${fill && !diagram ? color : "none"}"/>`);
    }
    if (diagram) {
      const vertices = closed ? points.slice(0, -1) : points;
      for (const [i, [px, py]] of vertices.entries()) {
        const pressed = activeStroke === index && activeNode === i;
        const label = `Stroke ${index + 1}, node ${i + 1} (${px}, ${py})`;
        nodes.push(`<circle class="stroke-node" data-stroke="${index}" data-node="${i}"
          role="button" tabindex="0" aria-pressed="${pressed}" aria-label="${label}"
          cx="${px}" cy="${py}" r="${nodeRadius}"
          stroke="${color}" stroke-width="${nodeRadius * .45}" fill="${i ? "white" : color}"
          opacity="${opacity}"><title>${label}</title></circle>`);
        if (pressed) {
          nodeHighlight = `<circle cx="${px}" cy="${py}" r=".85" fill="#a34b13"
            stroke="white" stroke-width=".2" pointer-events="none" aria-hidden="true"/>`;
        }
      }
    }
  }
  return `<svg viewBox="${-halfWidth} ${-halfHeight} ${width} ${height}" style="width:${cssWidth}"
    ${diagram ? 'role="group" aria-label="Stroke nodes"' : 'aria-hidden="true"'}
    stroke-linecap="round" stroke-linejoin="round">
    ${guides(halfWidth, halfHeight, glyph.bounds)}${paths.join("")}${nodes.join("")}${nodeHighlight}</svg>`;
}

function title(glyph) {
  return glyph.names[0] || glyph.id;
}

function showTiles() {
  for (const group of grid.children) {
    if (group.open) openSections.add(group.dataset.section);
    else openSections.delete(group.dataset.section);
  }
  const sections = [...new Set(matches.map(({section}) => section))];
  const groups = Object.fromEntries(sections.map(section => [section, element("div", undefined, "tiles")]));
  for (const {glyph, section, name, character} of matches) {
    const button = element("button", undefined, "tile");
    button.type = "button";
    button.dataset.id = glyph.id;
    button.setAttribute("aria-pressed", glyph.id === selected);
    button.setAttribute("aria-label", section === "charmap" ? name + " · " + glyph.id : glyph.id);
    button.title = button.getAttribute("aria-label");
    if (!glyph.error) {
      const preview = element("span", undefined, "drawing");
      preview.innerHTML = drawing(glyph, false, true);
      button.append(preview);
    }
    button.append(element("span", character?.trim() ? character + " " + name : name, "tile-label"));
    groups[section].append(button);
  }
  grid.replaceChildren();
  for (const section of sections) {
    const tiles = groups[section];
    if (!tiles.childElementCount) continue;
    const group = element("details", undefined, "glyph-group");
    group.dataset.section = section;
    group.open = openSections.has(section);
    group.append(element("summary", section), tiles);
    grid.append(group);
  }
  byId("count").textContent = `${matches.length} of ${catalog.length} entries`;
}

function normalize(text) {
  return text.toLowerCase().replaceAll(/[-_]+/g, " ");
}

function filter() {
  const query = search.value.trim();
  const exact = Array.from(query).length === 1
    ? catalog.filter(entry => entry.section === "charmap"
      ? entry.character === query : entry.glyph.characters.includes(query)) : [];
  const terms = normalize(query).split(/\s+/);
  matches = exact.length ? exact : catalog.filter(entry =>
    terms.every(term => entry.searchText.includes(term))
  );
  showTiles();
}

function showInspector() {
  const glyph = glyphs.get(selected);
  if (!glyph) {
    inspector.replaceChildren(element("p", selected
      ? `“${selected}” is absent from the current file.`
      : "This file has no glyphs."));
    return;
  }
  inspector.replaceChildren(element("h2", title(glyph)));
  const metadata = [glyph.id, ...glyph.names.filter(name => name !== title(glyph))];
  inspector.append(element("p", metadata.join(" · "), "muted"));
  if (glyph.error) {
    inspector.append(element("p", glyph.error));
    return;
  }
  const views = element("div");
  views.id = "views";
  for (const [label, diagram] of [["Preview", false], ["Stroke nodes", true]]) {
    const figure = element("figure");
    figure.append(element("figcaption", label));
    const preview = element("div", undefined, "drawing");
    preview.innerHTML = drawing(glyph, diagram);
    figure.append(preview);
    views.append(figure);
  }
  inspector.append(views);
  const nodeSelection = element("p", nodeSelectionText(glyph), "muted");
  nodeSelection.id = "node-selection";
  nodeSelection.setAttribute("role", "status");
  inspector.append(nodeSelection);
  inspector.append(element("p", `Horizontal bounds (${glyph.bounds.join(", ")})`, "muted"));
  if (!glyph.strokes.length) {
    inspector.append(element("p", "This glyph has no strokes."));
    return;
  }
  inspector.append(element("h3", "Source strokes"));
  const list = element("ol");
  list.id = "strokes";
  for (const [index, stroke] of glyph.strokes.entries()) {
    const item = element("li", undefined, "stroke");
    item.dataset.stroke = index;
    const button = element("button", String(index + 1), "stroke-toggle");
    button.type = "button";
    button.dataset.stroke = index;
    button.setAttribute("aria-label", `Stroke ${index + 1}`);
    button.setAttribute("aria-pressed", index === activeStroke);
    const code = element("code");
    const closed = closesStroke(stroke.points);
    for (const [partIndex, part] of stroke.source.entries()) {
      if (partIndex % 2 === 0) {
        code.append(part);
        continue;
      }
      const point = (partIndex - 1) / 2;
      const nodeIndex = closed && point === stroke.points.length - 1 ? 0 : point;
      const coordinate = element("button", part, "source-node");
      coordinate.type = "button";
      coordinate.dataset.stroke = index;
      coordinate.dataset.node = nodeIndex;
      coordinate.setAttribute("aria-pressed", index === activeStroke && nodeIndex === activeNode);
      code.append(coordinate);
    }
    item.append(button, code);
    list.append(item);
  }
  inspector.append(list);
}

function selectGlyph(id) {
  selected = id;
  activeStroke = null;
  activeNode = null;
  for (const button of grid.querySelectorAll("button")) {
    button.setAttribute("aria-pressed", button.dataset.id === selected);
  }
  showInspector();
  remember();
}

grid.addEventListener("click", event => {
  const button = event.target.closest("button[data-id]");
  if (button) selectGlyph(button.dataset.id);
});
function nodeSelectionText(glyph) {
  if (activeNode === null) return "";
  const [x, y] = glyph.strokes[activeStroke].points[activeNode];
  return `Stroke ${activeStroke + 1}, node ${activeNode + 1} (${x}, ${y})`;
}

function updateSelection() {
  const glyph = glyphs.get(selected);
  const diagram = byId("views").lastElementChild.querySelector(".drawing");
  const focusedNode = diagram.contains(document.activeElement) ? document.activeElement.dataset : null;
  diagram.innerHTML = drawing(glyph, true);
  if (focusedNode) {
    diagram.querySelector(`[data-stroke="${focusedNode.stroke}"][data-node="${focusedNode.node}"]`)?.focus();
  }
  byId("node-selection").textContent = nodeSelectionText(glyph);
  for (const row of byId("strokes").querySelectorAll("button")) {
    const sameStroke = Number(row.dataset.stroke) === activeStroke;
    row.setAttribute("aria-pressed", sameStroke &&
      (row.dataset.node === undefined || Number(row.dataset.node) === activeNode));
  }
}

inspector.addEventListener("click", event => {
  const node = event.target.closest("[data-node]");
  const row = event.target.closest(".stroke");
  if (!node && !row) return;
  const index = Number((node || row).dataset.stroke);
  if (node) {
    const point = Number(node.dataset.node);
    activeNode = activeStroke === index && activeNode === point ? null : point;
    activeStroke = activeNode === null ? null : index;
  } else {
    activeStroke = activeStroke === index && activeNode === null ? null : index;
    activeNode = null;
  }
  updateSelection();
});
inspector.addEventListener("keydown", event => {
  const node = event.target.closest(".stroke-node");
  if (node && (event.key === "Enter" || event.key === " ")) {
    event.preventDefault();
    node.dispatchEvent(new MouseEvent("click", {bubbles: true}));
  }
});
search.addEventListener("input", () => {
  filter();
  remember();
});
search.addEventListener("keydown", event => {
  if (event.key === "Enter" && matches.length) selectGlyph(matches[0].glyph.id);
});
weight.addEventListener("change", () => {
  showTiles();
  showInspector();
  remember();
});

async function watch(revision) {
  try {
    const response = await fetch("/revision", {cache: "no-store"});
    const current = await response.json();
    if (current.revision !== revision) {
      location.reload();
      return;
    }
  } catch {
    // Retry if the server is temporarily unavailable.
  }
  setTimeout(() => watch(revision), 750);
}

async function start() {
  try {
    const response = await fetch("/data", {cache: "no-store"});
    font = await response.json();
  } catch {
    notice.textContent = "Waiting for the local server…";
    setTimeout(start, 750);
    return;
  }
  byId("file").textContent = font.filename;
  watch(font.revision);
  if (font.error) {
    notice.textContent = font.error;
    return;
  }
  byId("family").textContent = font.family;
  document.title = font.family + " · Glyph browser";
  byId("browser").hidden = false;
  byId("weight-control").hidden = false;
  notice.hidden = true;

  for (const [name, width] of Object.entries(font.weights)) {
    weight.add(new Option(`${name} (${width})`, name));
  }
  const savedWeight = state.get("weight");
  if (Object.hasOwn(font.weights, savedWeight)) weight.value = savedWeight;
  else if (Object.hasOwn(font.weights, "Regular")) weight.value = "Regular";

  const padding = Math.max(...Object.values(font.weights)) / 2 + 1;
  for (const glyph of font.glyphs) {
    if (!glyph.error) glyph.drawingSize = drawingSize(glyph, padding);
  }
  glyphs = new Map(font.glyphs.map(glyph => [glyph.id, glyph]));
  catalog = [
    ...font.charmap.filter(entry => glyphs.has(entry.id)).map(({id, name, character}) => ({
      glyph: glyphs.get(id), section: "charmap", name, character,
      searchText: normalize(["charmap", id, name, character].join(" ")),
    })),
    ...font.glyphs.map(glyph => ({
      glyph, section: glyph.section, name: glyph.id,
      searchText: normalize([glyph.section, glyph.id, ...glyph.names, ...glyph.characters].join(" ")),
    })),
  ];
  selected ??= catalog[0]?.glyph.id;
  search.value = state.get("q") || "";
  filter();
  showInspector();
}
start();
</script>
</body>
</html>
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", nargs="+", type=Path, help="INI files to merge in order")
    parser.add_argument(
        "-p", "--port", type=int, default=8000,
        help="localhost port (default: 8000, use 0 for an available port)",
    )
    args = parser.parse_args()
    try:
        serve([path.resolve() for path in args.config], args.port)
    except (OSError, OverflowError) as exc:
        parser.exit(1, f"{parser.prog}: error: {exc}\n")


if __name__ == "__main__":
    main()
