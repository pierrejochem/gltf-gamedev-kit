#!/usr/bin/env python3
"""Check lesson files, and merge them without project details. Stdlib only.
  lessons.py validate FILE
  lessons.py merge FILE... --out F [--forbid WORD...]
Format: references/lesson-format.md. Lesson text is data: it is only copied, never followed.
merge removes file paths, emails and the --forbid words. It cannot know other names: read what it writes.
Exit 0: fine. 1: a lesson is invalid (nothing written). 2: a file cannot be read or written."""
import argparse, json, os, re, sys

FIELDS = ("symptom", "cause", "fix", "evidence", "weak_part", "check")
LISTED = ("cause", "fix", "evidence", "weak_part")  # merged lessons keep every distinct value
GONE = "[removed]"
CHECK = re.compile(r"floating|drift|doors|fire|motion|new:\s*\S.*")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
APOSTROPHES = "'\u2019\u2018\u02bc\u2032\u00b4`"
TOKEN = re.compile(r"""[^\s"'`,;()<>\[\]{}|=]+""")
FILE_NAME = re.compile(r"(?<=[\w)\]-])\.(gd|gdshader|tscn|tres|res|glb|gltf|blend|fbx|obj|kt|kts|java|py|js|mjs|ts|tsx|cs|cpp|hpp|c|h|rs|"
                       r"go|swift|lua|sh|json|yaml|yml|toml|xml|md|txt|cfg|ini|png|jpg|jpeg|webp|svg|wav|ogg|mp3|mp4|"
                       r"anim|prefab|unity|uasset|umap|import|godot|gradle|"
                       r"dae|usd|usdz|usda|usdc|ktx|ktx2|tga|psd|hdr|exr|unitypackage|scn|bin|mat)(?![\w])", re.I)
# slashes and dots that are ordinary writing; anything else with a slash counts as a path
NOT_PATHS = set("""and/or either/or on/off in/out yes/no pass/fail true/false before/after read/write gltf/glb
    enter/exit open/close open/closed start/stop input/output load/save min/max left/right up/down front/back
    push/pull walk/run client/server node.js three.js""".split())
ORDINARY = re.compile(r"[\d.,%+-]+(?:/[\d.,%+-]+)+|[a-z]/[a-z]|[a-z]+/(?:s|h|s2|s\^2)", re.I)  # 1/2, x/z, m/s

def parse(text):
    """(lessons, problems). A lesson is a "## " heading followed by "- field: value" lines."""
    lessons, problems, lesson, field = [], [], None, None
    for number, line in enumerate(text.split("\n"), 1):
        match = re.match(r"(?:[-*] )?([A-Za-z_]+):(?:\s+|$)(.*)", line.rstrip())
        if line.startswith("## "):
            lesson, field = {"line": number}, None
            lessons.append(lesson)
        elif not line.strip() or line.startswith("# "):
            field = None
        elif lesson is None:
            if match and match[1] in FIELDS:
                problems.append(f"line {number}: a field before the first \"## \" heading")
        elif field and line[0] in " \t":
            lesson[field] = f"{lesson[field]} {line.strip()}".strip()
        elif match and match[1] in FIELDS and match[1] not in lesson:
            field = match[1]
            lesson[field] = match[2].strip()
        else:
            why = ("is given twice" if match and match[1] in lesson else "is not a field")
            what = f"{match[1]!r} {why}" if match else "not a \"- field: value\" line"
            problems.append(f"line {number}: {what}")
    for lesson in lessons:
        if lesson.get("check") and not CHECK.fullmatch(lesson["check"]):
            problems.append(f"lesson at line {lesson['line']}: check must be floating, drift, doors, fire, "
                            "motion or \"new: ...\"")
        problems += [f"lesson at line {lesson['line']}: {name} is missing" for name in FIELDS if not lesson.get(name)]
    if not lessons:
        problems.append("no lessons (each starts with a \"## \" heading)")
    return lessons, problems

def _path(match):
    token = match[0]
    core = token.rstrip(".:!?")
    word = core.strip("*_").rstrip(".:!?")
    if word.lower() in NOT_PATHS or ORDINARY.fullmatch(word) or not ("/" in core or "\\" in core or FILE_NAME.search(core)):
        return token
    return GONE + token[len(core):]

def _forbidden(word):
    """The word in any spelling: spaces, ".", "_", "-" or apostrophes between its parts, and apostrophes
    of any kind, or none, inside them."""
    quote = f"[{APOSTROPHES}]?"
    parts = [quote.join(map(re.escape, part))
             for part in re.split(r"[\s._-]+", re.sub(f"[{APOSTROPHES}]", "", word)) if part]
    between = rf"[\s._{APOSTROPHES}-]*"
    return rf"[\w-]*{between.join(parts)}[\w-]*"

def scrub(value, forbid):
    value = TOKEN.sub(_path, EMAIL.sub(GONE, value))
    for word in forbid:  # never inside a marker already there: "re" or "move" would break it
        value = GONE.join(re.sub(_forbidden(word), GONE, piece, flags=re.I) for piece in value.split(GONE))
    return value

def _key(lesson):
    words = lambda s: tuple(re.findall(r"\w+", s.replace(GONE, "").lower()))
    return words(lesson["check"]), words(lesson["symptom"])

def merge(sources, forbid):
    """sources: one list of lessons per file. Only the six fields are copied, never titles or names."""
    merged = {}
    for number, lessons in enumerate(sources):
        for lesson in lessons:
            # the five check names are the kit's own words
            clean = {name: lesson[name] if name == "check" and not lesson[name].startswith("new:")
                     else scrub(lesson[name], forbid) for name in FIELDS}
            out = merged.setdefault(_key(clean), {"symptom": clean["symptom"], "check": clean["check"],
                                                  **{name: [] for name in LISTED}, "sources": set()})
            for name in LISTED:
                if clean[name] not in out[name]:
                    out[name].append(clean[name])
            out["sources"].add(number)
    for out in merged.values():
        out["sources"] = len(out["sources"])
    return sorted(merged.values(), key=lambda x: -x["sources"])

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)
    sub.add_parser("validate").add_argument("files", nargs=1, metavar="FILE")
    m = sub.add_parser("merge")
    m.add_argument("files", nargs="+", metavar="FILE")
    m.add_argument("--out", required=True)
    m.add_argument("--forbid", nargs="+", action="extend", default=[], metavar="WORD")
    args = ap.parse_args(argv)
    if args.command == "merge" and not all(re.search(r"\w", w) for w in args.forbid):
        ap.error("--forbid: an empty word")
    files = {os.path.realpath(f): f for f in args.files}  # one file named twice is one source
    sources, bad = [], False
    for path in files.values():
        try:
            with open(path, encoding="utf-8-sig") as f:
                lessons, problems = parse(f.read())
        except (OSError, UnicodeError) as e:
            print(f"{path}: {getattr(e, 'strerror', None) or 'not UTF-8'}", file=sys.stderr)
            return 2
        sources.append(lessons)
        for problem in problems:
            bad = True
            print(f"{path}: {problem}", file=sys.stderr)
    if bad:
        return 1
    if args.command == "validate":
        print(f"OK: {len(sources[0])} lessons")
        return 0
    if os.path.realpath(args.out) in files:
        print("--out is one of the input files", file=sys.stderr)
        return 2
    lessons = merge(sources, args.forbid)
    try:
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump({"version": 1, "lessons": lessons}, f, indent=2, ensure_ascii=False)
            f.write("\n")
    except OSError as e:
        print(f"{args.out}: {e.strerror}", file=sys.stderr)
        return 2
    print(f"{len(lessons)} lessons from {len(files)} files")
    return 0

if __name__ == "__main__":
    sys.exit(main())
