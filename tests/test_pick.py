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
    if c["id"] in ("questions", "ask"):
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

# Every path through the Search questions must end in picks, with no missing step
import ask
steps = {"m": "movie", "s": "series"}
def titles():
    k = list(ask.MOODS) + ["family"]
    return [{"id": f"tt{i}", "t": "ms"[i % 2], "l": "ar" if i % 3 == 0 else "en", "a": i % 5 == 0, "y": 1990 + i % 37, "k": [k[i % 19], k[i * 7 % 19]], "n": f"T{i}", "p": "/p", "d": "", "r": 7} for i in range(1200)]
def walk(files, code, depth=0):
    """-> (number of endings, most questions asked)"""
    found = [m for kind in steps.values() for m in json.loads(files.get(f"catalog/{kind}/ask/search={code}.json", '{"metas":[]}'))["metas"]]
    assert found, code
    assert f"catalog/movie/ask/search={code.capitalize()}.json" in files or f"catalog/series/ask/search={code.capitalize()}.json" in files
    if any(m["id"].startswith("tt") for m in found):
        return 1, depth
    assert len(found) == 1 and f"meta/movie/{found[0]['id']}.json" in files, code
    a, b = walk(files, code + "y", depth + 1), walk(files, code + "n", depth + 1)
    return a[0] + b[0], max(a[1], b[1])
paths, longest = walk(ask.build(titles(), "x"), ask.START)
assert paths > 20 and longest <= 11, (paths, longest)
print("ok", paths, "ways through the questions, at most", longest)
