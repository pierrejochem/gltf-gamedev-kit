#!/usr/bin/env python3
"""Photo-scanned CC0 textures, models and HDRIs from Poly Haven (polyhaven.com). Stdlib only.

    python3 scanned_assets.py search leather --type textures
    python3 scanned_assets.py get brown_leather --res 2k --out assets/

Say "from Poly Haven" wherever search results are shown: the API terms ask for it.
"""
import argparse, hashlib, json, os, re, sys, urllib.request

API = "https://api.polyhaven.com"
MAPS = {"Diffuse": "basecolor", "nor_gl": "normal", "arm": "orm", "Displacement": "height"}

def download(url):
    request = urllib.request.Request(url, headers={"User-Agent": "gltf-gamedev-kit (github.com/pierrejochem/gltf-gamedev-kit)"})
    with urllib.request.urlopen(request, timeout=120) as response:
        return response.read()

def search(query, kind="textures", fetch=download, limit=12):
    words = query.lower().split()
    found = [{"id": i, "name": a.get("name", i), "downloads": a.get("download_count", 0)}
             for i, a in json.loads(fetch(f"{API}/assets?t={kind}")).items()
             if all(w in " ".join([i, a.get("name", ""), *a.get("tags", []), *a.get("categories", [])]).lower() for w in words)]
    return sorted(found, key=lambda h: -h["downloads"])[:limit]

def save(out, name, entry, fetch):
    path = os.path.realpath(os.path.join(out, name))
    if not path.startswith(os.path.realpath(out) + os.sep):
        raise ValueError(f"refusing to write outside the output folder: {name}")
    if not entry["url"].startswith("https://dl.polyhaven.org/"):
        raise ValueError(f"unexpected download address: {entry['url']}")
    data = fetch(entry["url"])
    if hashlib.md5(data).hexdigest() != entry["md5"]:
        raise ValueError(f"checksum mismatch for {name}")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)
    return os.path.join(out, name)

def get(asset, out, res="2k", fetch=download):
    if not re.fullmatch(r"[A-Za-z0-9_-]+", asset):
        raise ValueError(f"not an asset id: {asset}")
    tree = json.loads(fetch(f"{API}/files/{asset}"))
    info = json.loads(fetch(f"{API}/info/{asset}"))
    os.makedirs(out, exist_ok=True)
    result = {"id": asset, "source": f"https://polyhaven.com/a/{asset}", "license": "CC0-1.0", "res": res}
    def at(key):
        if res not in tree[key]:
            raise ValueError(f"{asset} has no {res}; choose from {sorted(tree[key])}")
        return tree[key][res]
    if "hdri" in tree:
        files = [save(out, f"{asset}.hdr", at("hdri")["hdr"], fetch)]
    elif info.get("type") == 2:
        model = at("gltf")["gltf"]
        files = [save(out, f"{asset}.gltf", model, fetch)]
        files += [save(out, name, entry, fetch) for name, entry in model.get("include", {}).items()]
    else:
        files = [save(out, f"{asset}_{ours}.jpg", at(theirs)["jpg"], fetch) for theirs, ours in MAPS.items() if theirs in tree]
        if info.get("dimensions"):
            result["tile_metres"] = info["dimensions"][0] / 1000
    result["files"] = files
    with open(os.path.join(out, f"{asset}.json"), "w") as f:
        json.dump(result, f, indent=2)
    return result

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("action", choices=["search", "get"]); p.add_argument("what")
    p.add_argument("--type", default="textures", choices=["textures", "models", "hdris"])
    p.add_argument("--res", default="2k"); p.add_argument("--out", default="assets")
    a = p.parse_args()
    try:
        print(json.dumps(search(a.what, a.type) if a.action == "search" else get(a.what, a.out, a.res), indent=2))
    except (ValueError, OSError, KeyError) as error:
        sys.exit(f"scanned_assets: {error}")
