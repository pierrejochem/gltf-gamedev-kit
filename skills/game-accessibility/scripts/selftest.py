import json, os, tempfile, loc_check as l

base = {"HUD_AMMO": "{count} rounds", "GREET": "Hello %s", "QUIT": "Quit", "PCT": "100% done"}
good = {"HUD_AMMO": "{count} Schuss", "GREET": "Hallo %s", "QUIT": "Ende", "PCT": "100 % fertig"}
assert l.check(base, good) == []
bad = {"HUD_AMMO": "{anzahl} Schuss", "GREET": "Hallo", "QUIT": "", "EXTRA": "x", "PCT": "100 % fertig"}
kinds = sorted((k, p) for k, p, _ in l.check(base, bad))
assert kinds == [("EXTRA", "unused"), ("GREET", "placeholders"), ("HUD_AMMO", "placeholders"), ("QUIT", "empty")], kinds
assert l.check({"A": "Go"}, {}) == [("A", "missing", "")]
long = l.check({"B": "Start game"}, {"B": "Spiel jetzt sofort beginnen"}, max_growth=1.4)
assert [p for _, p, _ in long] == ["length"]
with tempfile.TemporaryDirectory() as tmp:
    csv_path = os.path.join(tmp, "t.csv")
    with open(csv_path, "w", encoding="utf-8") as f:
        f.write('keys,en,de\nQUIT,Quit,Ende\nA,"a, b",\n')
    tables = l.load(csv_path)
    assert tables["en"] == {"QUIT": "Quit", "A": "a, b"} and tables["de"] == {"QUIT": "Ende", "A": ""}
    for name, data in (("en", base), ("de", good)):
        with open(os.path.join(tmp, name + ".json"), "w", encoding="utf-8") as f:
            json.dump(data, f)
    assert l.load(os.path.join(tmp, "en.json"))["en"] == base
print("loc_check: all checks passed")
