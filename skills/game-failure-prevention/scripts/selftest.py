import os, tempfile, risk_scan as r

def scan(files):
    with tempfile.TemporaryDirectory() as tmp:
        for name, text in files.items():
            path = os.path.join(tmp, name); os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
        return sorted((f["rule"], f["file"], f["line"]) for f in r.scan(tmp))

frame = "extends Node\nfunc _process(delta):\n\tdurability -= 1\n\tx += speed * delta\n\ttimer -= 0.5 # half\n\tn += 1  # risk-ok: counts frames\n\nfunc _physics_process(delta):\n\tticks += 1\n"
assert scan({"a.gd": frame}) == [("frame-step", "a.gd", 3), ("frame-step", "a.gd", 5)]

rpc = '@rpc("any_peer", "reliable")\nfunc give(item):\n\tinventory.append(item)\n\n@rpc("any_peer")\nfunc move(v):\n\tif multiplayer.get_remote_sender_id() != owner_id:\n\t\treturn\n'
assert scan({"n.gd": rpc}) == [("rpc-trust", "n.gd", 1)]

bad_save = "func save_game(d):\n\tvar f := FileAccess.open(SAVE_PATH, FileAccess.WRITE)\n\tf.store_string(d)\n"
good_save = bad_save + "\tDirAccess.rename_absolute(tmp, SAVE_PATH)\n"
assert scan({"s.gd": bad_save}) == [("unsafe-save", "s.gd", 2)] and scan({"s.gd": good_save}) == []

sh = 'rm -rf "$ROOT/"*\nrm -rf "${DIR:?}/cache"\nrm -rf /tmp/build\nrm -fr $OUT\n'
assert scan({"x.sh": sh}) == [("broad-delete", "x.sh", 1), ("broad-delete", "x.sh", 4)]

res = {"project.godot": "[application]\n", "ok.tscn": "[gd_scene]\n", "m.gd": 'var a = load("res://ok.tscn")\nvar b = load("res://teather.tscn")\nvar c = "res://levels/%s.tscn" % n\nvar d = "res://levels/"\n'}
assert scan(res) == [("missing-resource", "m.gd", 2)]
assert scan({"m.gd": 'load("res://nope.tscn")\n'}) == []          # no project.godot: cannot resolve
assert scan({".godot/c.gd": frame, "clean.gd": "extends Node\n"}) == []
remap = {"project.godot": 'remaps={"res://a.wav": PackedStringArray("res://b.wav:es", "res://gone.wav:ja")}\ntr=["res://t.en.translation"]\n', "a.wav": "", "b.wav": ""}
assert scan(remap) == [("missing-resource", "project.godot", 1)], scan(remap)
ok = 'func _process(delta):\n\tvar v = Vector2.ZERO\n\tvelocity = Vector2.ZERO\n\tvelocity.x += 1\n\tv.y -= 1\n\tif Input.is_action_just_pressed("a"):\n\t\tindex += 1\n\t\tif b:\n\t\t\tindex += 2\n\thue -= 1.0\n'
assert scan({"a.gd": ok}) == [("frame-step", "a.gd", 10)], scan({"a.gd": ok})
print("risk_scan: all checks passed")
