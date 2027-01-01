"""One episode of every season: does its channel allow YouTube's embedded player? (needs the internet; run by hand)"""
import collections, json, pathlib, urllib.error, urllib.request
db = json.loads((pathlib.Path(__file__).resolve().parents[1] / "data" / "db.json").read_text("utf8"))
tally = collections.Counter()
for s in db["shows"].values():
    for n, v in s["seasons"].items():
        for e in list(v["episodes"].values())[:1] + list(v["episodes"].values())[-1:]:
            try:
                urllib.request.urlopen(f"https://www.youtube.com/oembed?format=json&url=https://www.youtube.com/watch?v={e['yt']}", timeout=20).read()
                r = "ok"
            except urllib.error.HTTPError as x:
                r = {401: "embedding off", 403: "private", 404: "gone"}.get(x.code, str(x.code))
            tally[r] += 1
            if r != "ok":
                print(r, s["name"], n, e["yt"])
print(dict(tally))
