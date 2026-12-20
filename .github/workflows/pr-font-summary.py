"""Generate a font summary and a glyph overlay from two committed Git trees."""

import argparse
import re
import subprocess
import sys
import unicodedata
from configparser import ConfigParser
from html import escape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from _glyphs import font_features, glyph_maps, load_glyphs, read_drawing
from draw import diff_sheet


def git(*args):
    return subprocess.check_output(["git", *args], encoding="utf-8")


def read_configs(revision, directory):
    files = git("ls-tree", "-z", "--name-only", revision, "--", f"{directory}/")
    for filename in files.split("\0"):
        path = Path(filename)
        if path.suffix == ".ini":
            config = ConfigParser(interpolation=None)
            config.optionxform = str
            config.read_string(git("show", f"{revision}:{filename}"), source=filename)
            yield path.stem, {section: dict(config[section]) for section in config.sections()}


def read_library(revision):
    return {
        name: drawing
        for _, config in read_configs(revision, "glyphs")
        for section in config.values()
        for name, drawing in section.items()
    }


def read_fonts(revision, library):
    fonts = {}
    for name, config in read_configs(revision, "fonts"):
        spec = ConfigParser(interpolation=None)
        spec.optionxform = str
        spec.read_dict(config)
        glyphs, compositions, _, _ = load_glyphs(spec, font_features(spec), library=library)
        _, encoded = glyph_maps(spec, glyphs, compositions)
        characters = {}
        for code, glyph in encoded.items():
            _, bounds, strokes = glyphs[glyph]
            drawing = "\n".join([repr(bounds), *(repr(tuple(stroke)) for stroke in strokes)])
            characters[code] = glyph, drawing
        config.pop("charmap", None)
        fonts[name] = characters, config
    return fonts


def character_changed(before, after):
    old_glyph, old_source = before
    new_glyph, new_source = after
    return old_glyph != new_glyph or (
        old_source != new_source and read_drawing(old_source) != read_drawing(new_source)
    )


def code_cell(value):
    if value is None:
        return "—"
    text = " ".join(value.splitlines()).replace("|", r"\|")
    if not text.strip():
        return "*Empty*"
    longest_run = max(map(len, re.findall(r"`+", text)), default=0)
    fence = "`" * (longest_run + 1)
    if text.startswith(("`", " ")) or text.endswith(("`", " ")):
        text = f" {text} "
    return f"{fence}{text}{fence}"


def code_point_cell(code):
    character = chr(code)
    label = f"U+{code:04X} {unicodedata.name(character, 'UNNAMED')}"
    if character.isprintable() and not character.isspace():
        sample = f"◌{character}" if unicodedata.category(character).startswith("M") else character
        label += f" {code_cell(sample)}"
    return label


def metadata_rows(before, after):
    rows = []
    for section in sorted(before.keys() | after.keys()):
        old = before.get(section, {})
        new = after.get(section, {})
        for key in sorted(old.keys() | new.keys()):
            old_value, new_value = old.get(key), new.get(key)
            if old_value != new_value:
                setting = code_cell(f"[{section}] {key}")
                rows.append(f"| {setting} | {code_cell(old_value)} | {code_cell(new_value)} |")
    return rows


def font_summary(before, after):
    fonts = []
    for font in sorted(before.keys() | after.keys()):
        old, old_config = before.get(font, ({}, {}))
        new, new_config = after.get(font, ({}, {}))
        changes = []
        for code in sorted(old.keys() | new.keys()):
            previous, current = old.get(code), new.get(code)
            if previous and current and not character_changed(previous, current):
                continue
            old_id = previous[0] if previous else None
            new_id = current[0] if current else None
            after_cell = code_cell(new_id)
            if old_id == new_id:
                after_cell += " (drawing changed)"
            changes.append(f"| {code_point_cell(code)} | {code_cell(old_id)} | {after_cell} |")

        settings = metadata_rows(old_config, new_config)
        if changes or settings:
            metadata = (new_config if font in after else old_config).get("meta", {})
            family = metadata.get("family") or font
            style = metadata.get("style", "Regular")
            name = f"{family} {style}" if style and style.casefold() != "regular" else family
            parts = [f"### {escape(name)}"]
            if settings:
                parts.extend(["**Metadata changes**", "\n".join(
                    ["| Setting | Before | After |", "| --- | --- | --- |", *settings]
                )])
            if changes:
                parts.append("\n".join(
                    ["| Code point | Before | After |", "| --- | --- | --- |", *changes]
                ))
            fonts.append("\n\n".join(parts))

    return "\n\n".join(fonts) + "\n" if fonts else "No changes to encoded glyphs or font settings.\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before")
    parser.add_argument("after")
    parser.add_argument("--svg", type=Path, required=True)
    args = parser.parse_args()
    old_library, new_library = read_library(args.before), read_library(args.after)
    before = read_fonts(args.before, old_library)
    after = read_fonts(args.after, new_library)

    def drawings(fonts):
        return {
            f"{face.replace('-', ' ')} U+{code:04X}": source
            for face, (characters, _) in fonts.items()
            for code, (_, source) in characters.items()
        }

    svg = diff_sheet(old_library | drawings(before), new_library | drawings(after),
                     columns=5, selectors=[], fit_width=True)
    args.svg.write_text(svg, encoding="utf-8")
    print(font_summary(before, after), end="")


if __name__ == "__main__":
    main()
