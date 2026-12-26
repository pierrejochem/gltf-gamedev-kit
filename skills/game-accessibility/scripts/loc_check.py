#!/usr/bin/env python3
"""Checks translations against the source language. Stdlib only.
usage: python3 loc_check.py translations.csv [--base en]      (Godot style: keys,en,de,...)
       python3 loc_check.py en.json de.json fr.json           (flat key: text; first is the source)
Reports missing, empty and unused keys, different placeholders and text that grew too long.
Exit code 1 if anything but length was found.
"""
import argparse, csv, json, os, re, sys

PLACEHOLDER = re.compile(r"\{\w*\}|%(?:\d+\$)?[-+0#]*\d*(?:\.\d+)?[sdif]")

def load(path):
    """Returns {language: {key: text}}."""
    if path.lower().endswith(".json"):
        with open(path, encoding="utf-8-sig") as f:
            return {os.path.splitext(os.path.basename(path))[0]: json.load(f)}
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.reader(f))
    languages = rows[0][1:]
    return {lang: {r[0]: (r[i + 1] if i + 1 < len(r) else "") for r in rows[1:] if r and r[0]} for i, lang in enumerate(languages)}

def check(source, target, max_growth=1.6):
    """List of (key, problem, detail)."""
    out = []
    for key, text in source.items():
        if key not in target:
            out.append((key, "missing", "")); continue
        other = target[key]
        if not other.strip():
            out.append((key, "empty", "")); continue
        a, b = sorted(PLACEHOLDER.findall(text)), sorted(PLACEHOLDER.findall(other))
        if a != b:
            out.append((key, "placeholders", "%s -> %s" % (a, b)))
        if len(text) >= 8 and len(other) > len(text) * max_growth:
            out.append((key, "length", "%d -> %d characters" % (len(text), len(other))))
    out += [(key, "unused", "") for key in target if key not in source]
    return out

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("files", nargs="+"); ap.add_argument("--base", default="en"); ap.add_argument("--max-growth", type=float, default=1.6)
    a = ap.parse_args()
    tables = {}
    for path in a.files:
        tables.update(load(path))
    base = a.base if a.base in tables else next(iter(tables))
    failed = False
    for lang, table in tables.items():
        if lang == base:
            continue
        problems = check(tables[base], table, a.max_growth)
        print("%s: %d problem(s)" % (lang, len(problems)))
        for key, problem, detail in problems:
            print("  %-12s %s %s" % (problem, key, detail))
            failed = failed or problem != "length"
    sys.exit(1 if failed else 0)

if __name__ == "__main__":
    main()
