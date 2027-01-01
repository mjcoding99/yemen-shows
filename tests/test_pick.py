"""Every answer must lead to a page that exists, and every pick to a real title."""
import json, pathlib, sys, tempfile, urllib.parse
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import pick

t = lambda i: {"id": f"tt{i}", "type": "movie", "name": f"T{i}", "year": "2020", "about": "", "poster": "/p", "back": None, "score": 7, "mins": 90, "seasons": 0, "genres": []}
pool = {"lists": {f"{k}.{l}.live.{g}": [t(i) for i in range(6)] for k in ("movie", "series") for l in ("ar", "en") for g in ("comedy", "heist", "any")}}
pool["lists"]["movie.en.animated.anime"] = [t(i) for i in range(6)]
pick.OUT = pathlib.Path(tempfile.mkdtemp())
files = pick.build(pool)
seen, todo = set(), ["pick:start"]
while todo:
    pid = todo.pop()
    if pid in seen:
        continue
    seen.add(pid)
    assert f"meta/movie/{pid}.json" in files, pid
    buttons = json.loads(files[f"stream/movie/{pid}.json"])["streams"]
    assert buttons, pid
    for b in buttons:
        q = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(b["externalUrl"]).query))
        if q["id"].startswith("pick:"):
            todo.append(q["id"])
        else:
            assert q["id"].startswith("tt") and q["type"] in ("movie", "series")
assert len(seen) == sum(f.startswith("meta/") for f in files), "a page can't be reached"
print("ok", len(seen), "pages")
