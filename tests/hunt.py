"""YouTube playlists that might hold the Yemeni shows we have no episodes for (run by hand, results in the log)."""
import json, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import update as u
names = json.loads((u.ROOT / "data" / "report.json").read_text("utf8"))["on_tmdb_without_video"]
CTX = {"client": {"clientName": "WEB", "clientVersion": f"2.{u.NOW:%Y%m%d}.00.00", "hl": "ar", "gl": "YE"}}
for full in names:
    name = re.sub(r" \(.*\)$", "", full)
    print("HUNT ##", full)
    for q, p in ((f"مسلسل {name} اليمني", "EgIQAw=="), (f"مسلسل {name} اليمني الحلقة 1", "EgIQAQ==")):
        n = 0
        try:
            for x in u.walk(u.http("https://www.youtube.com/youtubei/v1/search?prettyPrint=false", {"context": CTX, "query": q, "params": p})):
                v = x.get("videoRenderer") or x.get("lockupViewModel") if isinstance(x, dict) else None
                if not v:
                    continue
                s = json.dumps(v, ensure_ascii=False)
                if "videoRenderer" in x:
                    row = [v["videoId"], "".join(r["text"] for r in v["title"]["runs"])[:80], v.get("ownerText", {}).get("runs", [{}])[0].get("text"), v.get("lengthText", {}).get("simpleText"), "BADGE_STYLE_TYPE_VERIFIED" in s]
                else:
                    row = [v.get("contentId"), v.get("metadata", {}).get("lockupMetadataViewModel", {}).get("title", {}).get("content", "")[:80],
                           re.findall(r'"content": "([^"]{2,60})"', json.dumps(v.get("metadata", {}), ensure_ascii=False))[1:3], re.findall(r'"text": "([^"]*\d[^"]*)"', s)[:1]]
                print("HUNT", json.dumps(row, ensure_ascii=False))
                n += 1
                if n == 5:
                    break
        except Exception as e:
            print("HUNT error", repr(e)[:150])
