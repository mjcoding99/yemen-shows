"""Every kind in the manifest must have a file with three different titles."""
import json, pathlib, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import pick

t = lambda i: {"id": f"tt{i}", "type": "movie", "name": f"T{i}", "year": "2020", "about": "", "poster": "/p", "back": None, "score": 7, "mins": 90, "seasons": 0, "genres": []}
pool = {"lists": {f"{f[2]}.{g}": [t(i) for i in range(6)] for f in pick.FOLDERS.values() for g in ("comedy", "truestory", "history", "any")}}
pool["lists"]["movie.en.animated.anime"] = [t(i) for i in range(6)]
pool["lists"]["series.ar.animated.any"] = [t(i) for i in range(6)]
pick.OUT = pathlib.Path(tempfile.mkdtemp())
files = pick.build(pool)
n = 0
for c in json.loads(files["manifest.json"])["catalogs"]:
    if c["id"] == "questions":
        continue
    for o in c["extra"][0]["options"]:
        assert o.replace(" ", "").replace("-", "").isalpha(), o
        metas = json.loads(files[f"catalog/{c['type']}/{c['id']}/genre={o}.json"])["metas"]
        assert len({m["id"] for m in metas}) == 3
        n += 1
assert n == 26, n

assert json.loads(files["stream/movie/pick:start.json"])["streams"][0]["externalUrl"].startswith("https://")
assert len(json.loads(files["play/titles.json"])) == 6
print("ok", n, "kinds")
