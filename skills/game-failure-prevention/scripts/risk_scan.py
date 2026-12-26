#!/usr/bin/env python3
"""Looks for patterns behind known game failures in a Godot project and shell scripts. Stdlib only.
usage: python3 risk_scan.py [project folder] [--json]
A finding is a place to check, not a proven bug. Silence one with a comment: # risk-ok: reason
Exit code 1 when there are findings.
"""
import argparse, json, os, re, sys

SKIP = {".git", ".godot", "node_modules", "build", ".import", "__pycache__"}
STEP = re.compile(r"^\s*[\w.\[\]]+\s*[+-]=\s*-?\d+(\.\d+)?\s*(#.*)?$")
RES = re.compile(r"[\"'](res://[^\"'\n]*)[\"']")
RM = re.compile(r"\brm\s+(-\w*r\w*f\w*|-\w*f\w*r\w*)\s+\"?\$(?!\{\w+:\?)")

def body(lines, start):
    """Indices of the lines of the function whose 'func' line is at start."""
    for i in range(start + 1, len(lines)):
        if lines[i].strip() and not lines[i][0].isspace():
            return
        yield i

def per_press(lines, start, j):
    """True if line j sits under a condition that fires once per key press."""
    depth = len(lines[j]) - len(lines[j].lstrip())
    for k in range(j - 1, start, -1):
        indent = len(lines[k]) - len(lines[k].lstrip())
        if lines[k].strip() and indent < depth:
            if "_just_" in lines[k]:
                return True
            depth = indent
    return False

def reset_each_frame(lines, start, j):
    """True if the changed value is assigned earlier in the same function, so it does not accumulate."""
    name = re.split(r"[+\-]=", lines[j])[0].strip().split(".")[0].split("[")[0]
    assign = re.compile(r"^\s*(var\s+)?%s\s*(:\s*\w+\s*)?:?=(?!=)" % re.escape(name))
    return any(assign.match(lines[k]) for k in range(start + 1, j))

def check_gd(lines, add):
    saves_safely = any("rename" in l for l in lines)
    for i, line in enumerate(lines):
        if re.match(r"func _process\b", line):
            for j in body(lines, i):
                if STEP.match(lines[j]) and not per_press(lines, i, j) and not reset_each_frame(lines, i, j):
                    add("frame-step", j, "changes by a fixed amount every rendered frame: multiply by delta or move to _physics_process")
        if line.startswith("@rpc") and "any_peer" in line:
            func = next((j for j in range(i, len(lines)) if "func " in lines[j]), None)
            if func is not None and not any("get_remote_sender_id" in lines[j] for j in body(lines, func)):
                add("rpc-trust", i, "any peer may call this and the sender is not checked")
        if not saves_safely and re.search(r"FileAccess\.open\(.*save.*FileAccess\.WRITE", line, re.I):
            add("unsafe-save", i, "a crash while writing destroys the save: write a temporary file, keep a backup, rename")

def scan(root):
    findings = []
    godot = os.path.isfile(os.path.join(root, "project.godot"))
    for folder, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIP]
        for name in files:
            ext = os.path.splitext(name)[1]
            if ext not in (".gd", ".sh", ".tscn", ".tres", ".cfg", ".godot"):
                continue
            path = os.path.join(folder, name); rel = os.path.relpath(path, root)
            with open(path, encoding="utf-8", errors="replace") as f:
                lines = f.read().splitlines()

            def add(rule, i, why, lines=lines, rel=rel):
                if "risk-ok" not in lines[i]:
                    findings.append({"rule": rule, "file": rel, "line": i + 1, "why": why})

            if ext == ".gd":
                check_gd(lines, add)
            if ext == ".sh":
                for i, line in enumerate(lines):
                    if RM.search(line):
                        add("broad-delete", i, "an empty variable widens this delete: use ${VAR:?} and check the folder")
            elif godot:
                for i, line in enumerate(lines):
                    for target in RES.findall(line):
                        if any(c in target for c in "%{*") or target.endswith(("/", "res:/")) or target.startswith("res://.godot"):
                            continue
                        file = re.sub(r":[a-z]{2,3}(_[A-Za-z]+)?$", "", target[6:].split("::")[0])  # locale remap suffix
                        if file.endswith(".translation"):  # generated on import
                            continue
                        if not os.path.exists(os.path.join(root, file)):
                            add("missing-resource", i, "%s does not exist (a typo fails silently until that code runs)" % target)
    return findings

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("root", nargs="?", default="."); ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if not os.path.isdir(a.root):
        sys.exit("no such folder: " + a.root)
    found = scan(a.root)
    if a.json:
        print(json.dumps(found, indent=1))
    else:
        for f in found:
            print("%(file)s:%(line)d  %(rule)s: %(why)s" % f)
        print("%d finding(s)" % len(found))
    sys.exit(1 if found else 0)

if __name__ == "__main__":
    main()
